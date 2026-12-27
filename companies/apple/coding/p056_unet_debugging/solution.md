# Solution p056: Debug a PyTorch UNet

The four faults are the input size in the driver, the `bilinear` default in the decoder block, the kernel size of the last convolution, and the `num_classes` argument. The source names these four places. `unet_torch.py` holds the repaired PyTorch code.

I did not run `unet_torch.py` with real PyTorch, because PyTorch is not installed here. I ran it, and the buggy listing after each fix, on a small stand-in for `torch` that only tracks shapes and weight counts. Run `python3 unet_torch.py` once on a machine with PyTorch before you rely on it.

**Clarifying questions:**

- Is the assertion the specification? Yes, so the target is (1, 2, 388, 388) and I do not edit it. The two classes in the paper are cell and background.
- Must the network match the 2015 paper, or is any network with the right output shape fine? It must match the paper.
- Are the convolutions meant to have no padding? The target of 388 fits an input of 572 only without padding.
- May I change the driver as well as the model? Yes, because two of the faults are there.
- Can I run the code and add prints? I ask this first, because it decides whether I trace by hand.

**Brute force:** Change one suspicious value, run the code, and repeat. With $k$ suspicious values that each have two choices, there are up to $2^k$ combinations. Each run costs a full forward pass. The method can also stop at a wrong answer, because some wrong networks give the right output shape. Follow-up 4 shows examples.

**Optimal approach:** The key insight is that every layer changes the shape by a small fixed rule. You can therefore compute the shape after every stage on paper and compare it with the code. The first stage that differs contains a fault.

The rules for the correct network are these:

- A 3x3 convolution with no padding removes 2 from the height and the width. A pair of them removes 4.
- `MaxPool2d(2)` halves the height and the width and drops an odd last row.
- `ConvTranspose2d(c, c // 2, 2, stride=2)` doubles the height and the width and halves the channels.
- The skip map is cropped to the size of the decoder map, and concatenation adds the channels.
- A 1x1 convolution changes only the channels.

I work in this order:

1. **Read the driver first:** The assertion says 2 output channels, so `num_classes` must be 2. It says 388 rows, so I compute the input size backward. Each up stage satisfies $out = 2 \cdot in - 4$, which gives 388, 196, 100, 52, 28. Then I undo the down stages: 28, 64, 136, 280, 568. Undoing the first pair of convolutions adds 4, so the input is 572.
2. **Check the channels at the first concatenation:** `up1` receives 1024 channels, and the skip map has 512. With `bilinear=True` the upsampling keeps 1024, so the result has $1024 + 512 = 1536$ channels. The next convolution expects 1024. The transposed convolution gives $512 + 512 = 1024$, so the flag must be `False`.
3. **Check the last layer:** A kernel of size $k$ without padding removes $k - 1$ rows. A 3x3 kernel gives 386 and a 1x1 kernel gives 388.
4. **Run again after every fix:** One fault can hide the others. Only the first fault below stops the program with a crash inside the model.

| State of the code | What you see |
|---|---|
| As given | `up1` crashes. It expected 1024 channels and got 1536. |
| Decoder flag fixed | Output (1, 3, 322, 322) |
| Last kernel also fixed | Output (1, 3, 324, 324) |
| Input size also fixed | Output (1, 3, 388, 388) |
| Class count also fixed | Output (1, 2, 388, 388), and the assertion passes |

The four edits are:

```python
def __init__(self, in_ch, out_ch, bilinear=False):           # was True
self.final = nn.Conv2d(64, num_classes, kernel_size=1)       # was 3
image = torch.randn(1, 1, 572, 572)                          # was 512, 512
model = UNet(num_classes=2)                                  # was 3
```

An input of 512 does not crash the repaired model. It gives 324, and `down3` silently drops a row because it pools a map with 121 rows. The paper asks for an input size where every pooling layer sees an even size.

**Why it is optimal:** A hand trace visits each stage once. Any correct check must look at every stage, because a fault in a stage that you skip can stay hidden. The backward step also gives only one answer. Each step $x \mapsto 2x - 4$ and each step $x \mapsto x/2 - 4$ on even sizes can be undone in one way, so 572 is the only size that reaches 388 without a dropped row. The tests confirm this by a search over all sizes up to 699. If dropped rows are allowed, all 16 sizes from 572 to 587 give 388.

**Complexity:** For depth $d$, `trace_unet`, `repair`, `find_bugs` and both cost functions take $O(d)$ time. The lists that they return or build have $O(d)$ entries. `input_size_for_output` takes $O(d)$ time and $O(1)$ extra space. `center_crop` copies the $h \times w$ result and also checks the length of each of the $r$ rows, so it takes $O(r + hw)$ time.

**Variants:**

- **`use_skip` or `concat`:** With the skip map left out, the transposed convolution gives 512 channels and the next convolution expects 1024. The crash is again at `up1`, but the number is now too small. More channels than expected suggests a wrong upsampling branch. Fewer channels suggests a missing skip map.
- **`bias` or `inplace`:** The source says that the channel trace also finds these. That does not hold, because neither flag changes a shape. `bias=False` only removes weights, and it is normal when a batch norm layer follows. `inplace=True` on a ReLU saves memory and is fine right after a convolution. It causes an autograd error when it overwrites a value that the backward pass still needs. You find these faults by reading the code or by running a backward pass.
- **Padded convolutions:** With `padding=1`, the 3x3 layers keep the size. An input of 512 gives 512. An input of 572 gives 560, because the pooling of 143 and then 71 drops a row each time. The usual fix is to pad the input to a multiple of 16 and crop the output.
- **Working bilinear decoder:** Upsampling does not change the channels, so the block needs a convolution that halves them. The paper describes its up-convolution as upsampling followed by a 2x2 convolution. The version below uses a 1x1 convolution, which keeps the size. I did not run it.

```python
self.up = nn.Sequential(
    nn.Upsample(scale_factor=2, mode="bilinear", align_corners=True),
    nn.Conv2d(in_ch, in_ch // 2, kernel_size=1),
)
```

**Follow-ups:**

1. **Weights and compute:** The network has 31,030,658 weights with 1 input channel and 2 classes. The stages `down4` and `up1` hold 23.3 million of them, which is 75%. One forward pass on 572 x 572 needs about 150 billion multiply-adds, or about 300 billion floating point operations when you count both. The source says a few GFLOPs, and that is far too low. It also says that the two bottleneck blocks dominate the compute, but they need only 22% of it. The work is spread between about 8% and 15% per stage, because each halving of the size comes with a doubling of the channels. The last layer needs almost nothing.
2. **No padding and cropping:** Without padding, every output pixel depends only on real image pixels. This lets the network cut a large image into tiles whose outputs join without a seam. The cost is an output that is smaller than the input. The skip map is then larger than the decoder map, so it must be cropped around the center to stay aligned.
3. **The 1x1 layer:** It is a linear classifier on the 64 features of each pixel, with the same weights at every position. The earlier layers have already collected the context. It has only 130 weights here. The outputs are raw scores, so they go directly into `nn.CrossEntropyLoss`, which applies the softmax itself.
4. **A passing assertion with a wrong network:** This can happen. With `bilinear=True` and the skip map left out, `up1` gets exactly 1024 channels. Every shape matches, and the network has lost its skip connections. An input of 580 also gives 388, but pooling drops rows. A 3x3 last layer with `padding=1` keeps 388 too. The assertion is needed, but I also check the weight count and read the forward method.
5. **Right shapes but no learning:** First I try to overfit one small batch. If the loss does not go near zero, there is a bug. I check that labels are cropped to the same center as the output, that they are class indices of type long, and that there is no extra softmax before the loss. Then I check the learning rate, the input scaling, `zero_grad`, train and eval mode, and whether every parameter gets a gradient. With few foreground pixels, I also look at Dice or IoU, because pixel accuracy can look good for an all-background answer.
6. **Larger images:** I cut the image into input tiles of 572 with a step of 388, so that the output tiles touch. Each input tile has 92 extra pixels on every side, since $(572 - 388) / 2 = 92$. At the image border I fill the missing context by mirroring, as the paper does. Input tiles overlap and output tiles do not.
7. **Tests to add:** I add one test for the output shape and one for the shape after every stage. A test for the weight count catches a swapped upsampling branch. A one-batch overfit test catches broken gradients. A last test sets the skip maps to zero and checks that the output changes.

**Pitfalls:**

- Editing the assertion hides the fault. The assertion is the specification.
- Changing `DoubleConv` to accept 1536 channels removes the crash, but the network no longer matches the paper.
- Adding `padding=1` to reach a round size like 512 also leaves the paper.
- A crop with a target larger than the map gives a negative offset. Python slices then count from the end and return a wrong block without an error.
- `(h - th) // 2` on both sides leaves one row too many when the difference is odd. Use the start offset plus the target size.
- One line in the source says that a flag which gates the skip connection must be on, and its worked fix sets `bilinear=False`. The listing follows the worked fix. The name of the flag does not decide its value. The channel count does.

**How to say it in the interview:**

1. "I start with the driver, because the assertion is the specification. It wants 2 channels and 388 by 388."
2. "The original U-Net has no padding, so each 3x3 layer removes 2. I work backward from 388 and get 572. The driver uses 512, so that is one fault, and the 3 classes are another."
3. "Now I trace channels into the first up block. I have 1024 from below and 512 from the skip, and the convolution expects 1024. So the upsampling must halve the channels, and the flag has to select the transposed convolution."
4. "The last layer should be 1x1. A 3x3 layer would give 386."
5. "I make one fix at a time and run again, because the crash hides the other faults."
6. "The assertion passes now. I also check the shape after each stage and the weight count, about 31 million, because a wrong network can still give the right output shape."

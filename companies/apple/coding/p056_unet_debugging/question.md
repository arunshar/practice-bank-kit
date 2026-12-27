# p056: Debug a PyTorch UNet

**Kind:** coding | **Topic:** deep learning basics | **Roles:** MLE (image and video) | **Level:** untagged | **Round:** phone screen, 45 min | **Difficulty:** medium | **Reported:** Feb 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Feb 2026). The source describes the task and the kinds of fault, but it does not have the exact file from the interview. The listing below is my own version. It follows the source's reconstruction and has the same faults.

## Problem

The round mixes questions about ML concepts with a debugging task. You get a PyTorch version of the U-Net from the 2015 paper by Ronneberger and others. You also get the input and output that it should have. The code either crashes or returns the wrong shape. Find every fault and fix it.

The report gives these facts about the task:

- The code is mostly correct. It has four faults, and each fix changes one value.
- The real file may have about 200 lines, and you have about 20 minutes to read it.
- The network must match the paper, so passing the last assertion is not enough.

**The code to debug:**

```python
import torch
from torch import nn

def center_crop(x, target):
    h, w = x.shape[-2:]
    th, tw = target.shape[-2:]
    top, left = (h - th) // 2, (w - tw) // 2
    return x[:, :, top:top + th, left:left + tw]

class DoubleConv(nn.Module):
    def __init__(self, in_ch, out_ch):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=3),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.net(x)

class Down(nn.Module):
    def __init__(self, in_ch, out_ch):
        super().__init__()
        self.pool = nn.MaxPool2d(2)
        self.conv = DoubleConv(in_ch, out_ch)

    def forward(self, x):
        return self.conv(self.pool(x))

class Up(nn.Module):
    def __init__(self, in_ch, out_ch, bilinear=True):
        super().__init__()
        if bilinear:
            self.up = nn.Upsample(scale_factor=2, mode="bilinear", align_corners=True)
        else:
            self.up = nn.ConvTranspose2d(in_ch, in_ch // 2, kernel_size=2, stride=2)
        self.conv = DoubleConv(in_ch, out_ch)

    def forward(self, x, skip):
        x = self.up(x)
        return self.conv(torch.cat([center_crop(skip, x), x], dim=1))

class UNet(nn.Module):
    def __init__(self, in_channels=1, num_classes=2):
        super().__init__()
        self.in_conv = DoubleConv(in_channels, 64)
        self.down1 = Down(64, 128)
        self.down2 = Down(128, 256)
        self.down3 = Down(256, 512)
        self.down4 = Down(512, 1024)
        self.up1 = Up(1024, 512)
        self.up2 = Up(512, 256)
        self.up3 = Up(256, 128)
        self.up4 = Up(128, 64)
        self.final = nn.Conv2d(64, num_classes, kernel_size=3)

    def forward(self, x):
        s1 = self.in_conv(x)
        s2 = self.down1(s1)
        s3 = self.down2(s2)
        s4 = self.down3(s3)
        x = self.down4(s4)
        x = self.up1(x, s4)
        x = self.up2(x, s3)
        x = self.up3(x, s2)
        x = self.up4(x, s1)
        return self.final(x)

image = torch.randn(1, 1, 512, 512)
model = UNet(num_classes=3)
out = model(image)
assert out.shape == (1, 2, 388, 388)
```

**The practice module:** The bank's tests need no PyTorch. I added a small shape model of the same network, so that you can write and test the reasoning. A shape is `(batch, channels, height, width)`. `UNetConfig` holds the settings, and its defaults are the correct network. Write these functions:

| Function | What it returns |
|---|---|
| `conv2d_shape(shape, in_channels, out_channels, kernel_size, padding=0)` | the output shape of `nn.Conv2d` with stride 1 |
| `max_pool2d_shape(shape)` | the output shape of `nn.MaxPool2d(2)` |
| `center_crop(grid, height, width)` | the middle block of a 2D grid, as a list of lists |
| `trace_unet(input_shape, config)` | a list of `(stage, output shape)` in forward order |
| `input_size_for_output(output_size, depth=4)` | the input height that the correct network needs for that output height |
| `repair(input_shape, config, target_shape)` | the correct input shape and config for the target |
| `find_bugs(input_shape, config, target_shape)` | the names of the settings that `repair` changes |
| `parameters_by_stage(config)` | the number of weights in each stage, as a dict |
| `macs_by_stage(input_shape, config)` | the multiply-adds of one forward pass in each stage, as a dict |

The stage names are `in_conv`, `down1`, `down2` and so on, then `up1`, `up2` and so on, then `final`. A layer that cannot accept its input raises `ShapeError`, and `trace_unet` puts the stage name in the attribute `stage`. `find_bugs` uses the order `input_shape`, `conv_padding`, `bilinear`, `use_skip`, `final_kernel`, `num_classes`.

## Examples

Examples 1 and 2 come from the source. The others are mine.

**Example 1:** The correct network turns an input of (1, 1, 572, 572) into an output of (1, 2, 388, 388).

**Example 2:** The correct network gives these shapes for that input, written as channels x height x width:

| Stage | Output |
|---|---|
| in_conv | 64 x 568 x 568 |
| down1 | 128 x 280 x 280 |
| down2 | 256 x 136 x 136 |
| down3 | 512 x 64 x 64 |
| down4 | 1024 x 28 x 28 |
| up1 | 512 x 52 x 52 |
| up2 | 256 x 100 x 100 |
| up3 | 128 x 196 x 196 |
| up4 | 64 x 388 x 388 |
| final | 2 x 388 x 388 |

**Example 3:** `input_size_for_output(4)` returns 188, and `input_size_for_output(390)` raises `ValueError`.

**Example 4:** `center_crop([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]], 1, 2)` returns `[[6, 7]]`.

**Example 5:** `find_bugs` on the correct input and config returns an empty list.

## Constraints

The source fixes the network and gives no limits for a program. I chose the limits of the practice module.

- The network has 4 down stages and 4 up stages. The channels go 64, 128, 256, 512, 1024 and back.
- The input has 1 channel and the output has 2 channels.
- All sizes, channel counts and kernel sizes are positive integers. Padding can be 0.
- The practice module accepts any depth of at least 1 and any `base_channels` of at least 1.

## Variants

- **Another flag:** The source says that the flag in the decoder may have another name, such as `use_skip`, `concat`, `bias` or `inplace`. The practice module has `use_skip` and `bias` in `UNetConfig`.
- **Padded convolutions (mine):** Many modern versions use `padding=1` in every 3x3 convolution. `UNetConfig` has `conv_padding` for this. Say what changes for inputs of 512 and 572.
- **Working bilinear decoder (mine):** Change the `Up` block so that `bilinear=True` also works.

## Follow-ups

The source says that the phone screen does not ask for the first one, but that it could come up. I wrote the others.

1. How many weights does the network have, and how much compute does one forward pass need? Which blocks dominate?
2. Why does the paper use unpadded convolutions and cropped skip maps?
3. Why is the last layer a 1x1 convolution?
4. Can the shape assertion pass while the network is still wrong?
5. The shapes are right, but the model does not learn. What do you check next?
6. How would you segment an image that is larger than 388 x 388?
7. Which tests would you add so that these faults do not come back?

## Assumptions

- **Exact code:** The source calls its buggy code a likely form. My listing is practice material, and the real file may look different.
- **Two views of the flag:** The source describes the decoder flag in two ways that do not agree. The listing uses one of them, and the solution explains both.
- **What may change:** The assertion states the target, so it stays. You may edit any other line, in the model or in the driver.
- **Which input size:** Several input sizes give the same output size, because pooling drops an odd last row. I return the one size for which no pooling layer drops a row.
- **Odd crops:** When the number of spare rows or columns is odd, the extra one goes from the bottom or the right. A crop to the full size returns a copy. A target of zero or a target larger than the grid raises `ValueError`.
- **Smallest maps:** A layer output needs at least one row and one column. A smaller result raises `ShapeError`.
- **Bad settings:** Zero, negative, fractional and boolean numbers raise `ValueError`. The three flags must be `True` or `False`.
- **What repair keeps:** It keeps `in_channels`, `base_channels`, `depth` and `bias`. It takes the batch size and the class count from the target.
- **Compute:** One multiply-add counts as one unit. Only convolutions and transposed convolutions count. Bias additions, ReLU, pooling and upsampling do not.

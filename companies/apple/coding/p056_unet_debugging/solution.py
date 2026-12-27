"""Shape bookkeeping for the 2015 U-Net, with no deep learning library.

A shape is (batch, channels, height, width), the same order that PyTorch uses.
The functions check shapes the way the PyTorch layers do, so a wrong setting
fails here at the same stage as in the real model.
"""

from dataclasses import dataclass, replace
from typing import Dict, List, NamedTuple, Sequence, Tuple, TypeVar

Shape = Tuple[int, int, int, int]
T = TypeVar("T")


class ShapeError(ValueError):
    """A layer got a shape that it cannot accept.

    The attribute stage holds the name of the stage, such as "up1". It is an
    empty string when a layer function is called on its own.
    """

    def __init__(self, message: str, stage: str = "") -> None:
        super().__init__(f"{stage}: {message}" if stage else message)
        self.message = message
        self.stage = stage


@dataclass(frozen=True)
class UNetConfig:
    """The settings of one U-Net. The defaults are the correct 2015 network.

    in_channels: channels of the input image.
    num_classes: channels of the output.
    base_channels: channels after the first stage. Each down stage doubles them.
    depth: number of down stages, which is also the number of up stages.
    conv_padding: padding of every 3x3 convolution.
    bilinear: True puts nn.Upsample in the up stages, and the rest of the up
        stage stays as it is. False uses nn.ConvTranspose2d.
    use_skip: False leaves the encoder map out of the up stages.
    final_kernel: kernel size of the last convolution, which has no padding.
    bias: whether the convolutions have bias weights.
    """

    in_channels: int = 1
    num_classes: int = 2
    base_channels: int = 64
    depth: int = 4
    conv_padding: int = 0
    bilinear: bool = False
    use_skip: bool = True
    final_kernel: int = 1
    bias: bool = True

    def __post_init__(self) -> None:
        sizes = ("in_channels", "num_classes", "base_channels", "depth", "final_kernel")
        for name in sizes + ("conv_padding",):
            value = getattr(self, name)
            minimum = 0 if name == "conv_padding" else 1
            # bool is a subclass of int, so True would otherwise pass as 1.
            if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
                raise ValueError(f"{name} must be an integer of at least {minimum}")
        for name in ("bilinear", "use_skip", "bias"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be True or False")


def _check_int(name: str, value: object, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_shape(shape: Sequence[int]) -> Shape:
    if len(shape) != 4:
        raise ValueError(f"a shape needs 4 numbers (N, C, H, W), got {shape!r}")
    for name, value in zip(("batch", "channels", "height", "width"), shape):
        _check_int(name, value, 1)
    n, c, h, w = shape
    return n, c, h, w


# ---------------------------------------------------------------- single layers


def conv2d_shape(
    shape: Shape, in_channels: int, out_channels: int, kernel_size: int, padding: int = 0
) -> Shape:
    """Return the output shape of nn.Conv2d with stride 1.

    Raises ShapeError when the channels of shape differ from in_channels, or
    when the padded map is smaller than the kernel.
    """
    n, c, h, w = _check_shape(shape)
    _check_int("in_channels", in_channels, 1)
    _check_int("out_channels", out_channels, 1)
    _check_int("kernel_size", kernel_size, 1)
    _check_int("padding", padding, 0)
    if c != in_channels:
        raise ShapeError(f"expected {in_channels} channels, got {c}")
    out_h = h + 2 * padding - kernel_size + 1
    out_w = w + 2 * padding - kernel_size + 1
    if out_h < 1 or out_w < 1:
        raise ShapeError(f"a {h}x{w} map is too small for kernel {kernel_size}")
    return n, out_channels, out_h, out_w


def max_pool2d_shape(shape: Shape) -> Shape:
    """Return the output shape of nn.MaxPool2d(2).

    An odd last row or column is dropped. Raises ShapeError when a side is 1.
    """
    n, c, h, w = _check_shape(shape)
    if h < 2 or w < 2:
        raise ShapeError(f"a {h}x{w} map is too small to pool")
    return n, c, h // 2, w // 2


def center_crop(grid: Sequence[Sequence[T]], height: int, width: int) -> List[List[T]]:
    """Return the height x width block from the middle of a 2D grid.

    When the number of spare rows or columns is odd, the extra one is removed
    from the bottom or the right. Raises ValueError when the rows have unequal
    lengths or when the target is empty or larger than the grid.
    """
    _check_int("height", height, 1)
    _check_int("width", width, 1)
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    if any(len(row) != cols for row in grid):
        raise ValueError("all rows must have the same length")
    # Without this check a negative offset would slice from the end of the list.
    if height > rows or width > cols:
        raise ValueError(f"cannot crop {rows}x{cols} to {height}x{width}")
    top = (rows - height) // 2
    left = (cols - width) // 2
    return [list(row[left:left + width]) for row in grid[top:top + height]]


# ---------------------------------------------------------------- whole network


class _Step(NamedTuple):
    stage: str
    shape: Shape  # output of the stage
    macs: int  # multiply-adds in the convolutions of the stage


def _double_conv(shape: Shape, in_ch: int, out_ch: int, padding: int) -> Tuple[Shape, int]:
    """Two 3x3 convolutions. Returns the output shape and the multiply-adds."""
    mid = conv2d_shape(shape, in_ch, out_ch, 3, padding)
    out = conv2d_shape(mid, out_ch, out_ch, 3, padding)
    macs = mid[2] * mid[3] * in_ch * out_ch * 9 + out[2] * out[3] * out_ch * out_ch * 9
    return out, macs


def _up_stage(x: Shape, skip: Shape, in_ch: int, cfg: UNetConfig) -> Tuple[Shape, int]:
    n, c, h, w = x
    macs = 0
    if not cfg.bilinear:
        # Each input pixel is spread over a 2x2 block of the output.
        macs = h * w * in_ch * (in_ch // 2) * 4
        c = in_ch // 2
    x = (n, c, 2 * h, 2 * w)
    if cfg.use_skip:
        if x[2] > skip[2] or x[3] > skip[3]:
            raise ShapeError(f"cannot crop {skip[2]}x{skip[3]} to {x[2]}x{x[3]}")
        x = (n, skip[1] + c, x[2], x[3])
    # The convolutions are built for in_ch channels, whatever the flags say.
    out, conv_macs = _double_conv(x, in_ch, in_ch // 2, cfg.conv_padding)
    return out, macs + conv_macs


def _walk(input_shape: Shape, cfg: UNetConfig) -> List[_Step]:
    x = _check_shape(input_shape)
    steps: List[_Step] = []
    stage = "in_conv"
    try:
        x, macs = _double_conv(x, cfg.in_channels, cfg.base_channels, cfg.conv_padding)
        steps.append(_Step(stage, x, macs))
        skips = [x]
        ch = cfg.base_channels
        for i in range(1, cfg.depth + 1):
            stage = f"down{i}"
            x, macs = _double_conv(max_pool2d_shape(x), ch, 2 * ch, cfg.conv_padding)
            ch *= 2
            steps.append(_Step(stage, x, macs))
            skips.append(x)
        skips.pop()  # the bottleneck is the decoder input and not a skip
        for i in range(1, cfg.depth + 1):
            stage = f"up{i}"
            x, macs = _up_stage(x, skips.pop(), ch, cfg)
            ch //= 2
            steps.append(_Step(stage, x, macs))
        stage = "final"
        x = conv2d_shape(x, ch, cfg.num_classes, cfg.final_kernel)
        macs = x[2] * x[3] * ch * cfg.num_classes * cfg.final_kernel ** 2
        steps.append(_Step(stage, x, macs))
    except ShapeError as err:
        raise ShapeError(err.message, stage) from None
    return steps


def trace_unet(input_shape: Shape, config: UNetConfig = UNetConfig()) -> List[Tuple[str, Shape]]:
    """Return (stage name, output shape) for every stage, in forward order.

    The names are in_conv, down1, down2, ..., up1, up2, ..., final. Raises
    ShapeError at the first stage that cannot run, with its name in stage.
    """
    return [(step.stage, step.shape) for step in _walk(input_shape, config)]


def input_size_for_output(output_size: int, depth: int = 4) -> int:
    """Return the input height that gives output_size in the correct network.

    The network has unpadded 3x3 convolutions and a 1x1 last layer. The answer
    is the size for which no pooling layer drops a row. Raises ValueError when
    no such size exists. Widths follow the same rule.
    """
    _check_int("output_size", output_size, 1)
    _check_int("depth", depth, 1)
    size = output_size
    for _ in range(depth):  # undo the up stages
        size += 4
        if size % 2:
            raise ValueError(f"no input gives an output of {output_size} at depth {depth}")
        size //= 2
    for _ in range(depth):  # undo the down stages
        size = 2 * (size + 4)
    return size + 4  # undo in_conv


def repair(
    input_shape: Shape, config: UNetConfig, target_shape: Shape
) -> Tuple[Shape, UNetConfig]:
    """Return the input shape and the config that produce target_shape.

    The result is the correct 2015 network. It keeps in_channels,
    base_channels, depth and bias from config. The batch and the class count
    come from target_shape. Raises ValueError when no input size fits the target.
    """
    _check_shape(input_shape)
    batch, classes, height, width = _check_shape(target_shape)
    fixed = replace(
        config, num_classes=classes, conv_padding=0, bilinear=False, use_skip=True, final_kernel=1
    )
    fixed_input = (
        batch,
        config.in_channels,
        input_size_for_output(height, config.depth),
        input_size_for_output(width, config.depth),
    )
    return fixed_input, fixed


def find_bugs(input_shape: Shape, config: UNetConfig, target_shape: Shape) -> List[str]:
    """Return the names of the settings that repair would change.

    The order is input_shape, conv_padding, bilinear, use_skip, final_kernel,
    num_classes. The list is empty when nothing is wrong.
    """
    fixed_input, fixed = repair(input_shape, config, target_shape)
    names = ["input_shape"] if tuple(input_shape) != fixed_input else []
    for name in ("conv_padding", "bilinear", "use_skip", "final_kernel", "num_classes"):
        if getattr(config, name) != getattr(fixed, name):
            names.append(name)
    return names


# ---------------------------------------------------------------- cost


def parameters_by_stage(config: UNetConfig = UNetConfig()) -> Dict[str, int]:
    """Return the number of trainable weights in each stage, in forward order."""

    def conv(in_ch: int, out_ch: int, kernel: int) -> int:
        return in_ch * out_ch * kernel ** 2 + (out_ch if config.bias else 0)

    def double(in_ch: int, out_ch: int) -> int:
        return conv(in_ch, out_ch, 3) + conv(out_ch, out_ch, 3)

    ch = config.base_channels
    counts = {"in_conv": double(config.in_channels, ch)}
    for i in range(1, config.depth + 1):
        counts[f"down{i}"] = double(ch, 2 * ch)
        ch *= 2
    for i in range(1, config.depth + 1):
        up = 0 if config.bilinear else conv(ch, ch // 2, 2)
        counts[f"up{i}"] = up + double(ch, ch // 2)
        ch //= 2
    counts["final"] = conv(ch, config.num_classes, config.final_kernel)
    return counts


def macs_by_stage(input_shape: Shape, config: UNetConfig = UNetConfig()) -> Dict[str, int]:
    """Return the multiply-adds of one forward pass in each stage.

    Only convolutions and transposed convolutions count, and bias additions do
    not. The numbers cover the whole batch. Raises ShapeError like trace_unet.
    """
    batch = _check_shape(input_shape)[0]
    return {step.stage: batch * step.macs for step in _walk(input_shape, config)}

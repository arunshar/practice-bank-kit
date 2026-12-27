"""The repaired PyTorch code for p056. It needs torch, so the bank's tests do not import it.

Run it with: python3 unet_torch.py
"""

import torch
from torch import nn


def center_crop(x, target):
    """Cut x to the height and width of target, around the middle."""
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
    def __init__(self, in_ch, out_ch, bilinear=False):  # fix: the default was True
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
        self.final = nn.Conv2d(64, num_classes, kernel_size=1)  # fix: it was 3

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


if __name__ == "__main__":
    image = torch.randn(1, 1, 572, 572)  # fix: it was 512 x 512
    model = UNet(num_classes=2)  # fix: it was 3
    with torch.no_grad():
        out = model(image)
    assert out.shape == (1, 2, 388, 388), out.shape
    print("output", tuple(out.shape), "weights", sum(p.numel() for p in model.parameters()))

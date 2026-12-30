from PIL import Image, ImageDraw
import os
import sys
import argparse


def render_tek4010(data, width=1024, height=1024, bg=(0, 0, 0), fg=(0, 255, 0), output_path=None):
    """Render Tektronix 4010/4014 plot data to an image."""
    img = Image.new('RGB', (width, height), bg)
    draw = ImageDraw.Draw(img)

    x0, y0 = 0, 0
    x2, y2 = 0, 0
    mode = 0
    yh = yl = xh = xl = 0
    pen_down = True
    plot_point_mode = False

    for ch in data:
        if ch == 0x1D:  # GS - graphics mode
            mode = 1
            yh = yl = xh = xl = 0
            continue
        elif ch == 0x1F:  # US - alpha mode
            mode = 0
            continue
        elif ch == 0x1E:  # RS - incremental plot mode
            mode = 40
            continue
        elif ch == 0x1C:  # FS - point plot mode
            plot_point_mode = True
            if mode == 0:
                mode = 5
            continue
        elif ch == 0x1B:  # ESC
            save_mode = mode
            mode = 30
            continue

        if mode == 30:
            if ch == 0x0D:
                mode = save_mode
                continue
            if 0x20 <= ch <= 0x3F:
                mode = 31
                continue
            else:
                mode = save_mode
                continue
        elif mode == 31:
            if ch < 0x20 or ch > 0x3F:
                mode = 0
            continue

        if mode == 40:
            if ch == 32:
                pen_down = False
            elif ch == 80:
                pen_down = True
            elif (ch & 0x70) == 0x40:
                if ch & 4:
                    y0 += 1
                if ch & 1:
                    x0 += 1
                if ch & 8:
                    y0 -= 1
                if ch & 2:
                    x0 -= 1
                if pen_down:
                    tx = x0
                    ty = height - 1 - y0
                    if 0 <= tx < width and 0 <= ty < height:
                        draw.point((tx, ty), fill=fg)
            continue

        if mode == 0:
            continue

        tag = (ch >> 5) & 3

        if mode == 1:
            if tag == 1:
                yh = (ch & 0x1F) * 32
                mode = 2
            elif tag != 0:
                mode = 2
        elif mode == 2:
            if tag == 3:
                yl = ch & 0x1F
                mode = 3
            else:
                mode = 3
        elif mode == 3:
            if tag == 1:
                xh = (ch & 0x1F) * 32
                mode = 4
            elif tag == 3:
                mode = 2
            elif tag != 0:
                mode = 4
        elif mode == 4:
            if tag == 2:
                xl = ch & 0x1F
                x0 = xh + xl
                y0 = yh + yl
                if x0 >= width:
                    x0 = width - 1
                if y0 >= height:
                    y0 = height - 1
                mode = 5
            elif tag == 0 and ch == 29:
                mode = 1
        elif mode == 5:
            if ch == 29:
                mode = 1
            elif tag != 0:
                yh = (ch & 0x1F) * 32
                mode = 6
        elif mode == 6:
            if tag == 3:
                yl = ch & 0x1F
                mode = 7
            else:
                mode = 7
        elif mode == 7:
            if tag == 1:
                xh = (ch & 0x1F) * 32
                mode = 8
            elif tag == 3:
                mode = 6
            elif tag != 0:
                mode = 8
        elif mode == 8:
            if tag == 2:
                xl = ch & 0x1F
                x2 = xh + xl
                y2 = yh + yl
                if x2 >= width:
                    x2 = width - 1
                if y2 >= height:
                    y2 = height - 1

                tx0 = x0
                ty0 = height - 1 - y0
                tx2 = x2
                ty2 = height - 1 - y2

                if plot_point_mode:
                    draw.point((tx2, ty2), fill=fg)
                else:
                    draw.line([(tx0, ty0), (tx2, ty2)], fill=fg, width=1)

                x0, y0 = x2, y2
                mode = 5
            elif tag == 0 and ch == 29:
                mode = 1
                yh = yl = xh = xl = 0

    if output_path:
        img.save(output_path)
    return img


def main():
    parser = argparse.ArgumentParser(description='Render Tektronix 4010/4014 .plt files to PNG images')
    parser.add_argument('input', nargs='?', help='Input .plt file (or directory)')
    parser.add_argument('-o', '--output', default='rendered', help='Output directory')
    parser.add_argument('-w', '--width', type=int, default=1024, help='Image width')
    parser.add_argument('-h', '--height', type=int, default=1024, help='Image height')
    parser.add_argument('--bg', default='000000', help='Background color (hex)')
    parser.add_argument('--fg', default='00FF00', help='Foreground color (hex)')
    args = parser.parse_args()

    if not args.input:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        args.input = os.path.join(script_dir, '..')

    bg_color = tuple(int(args.bg[i:i+2], 16) for i in (0, 2, 4))
    fg_color = tuple(int(args.fg[i:i+2], 16) for i in (0, 2, 4))

    os.makedirs(args.output, exist_ok=True)

    if os.path.isdir(args.input):
        plt_files = [f for f in os.listdir(args.input) if f.endswith('.plt')]
        plt_files.sort()
    else:
        plt_files = [args.input]

    for fname in plt_files:
        fpath = fname if os.path.isfile(fname) else os.path.join(args.input, fname)
        out_name = os.path.splitext(os.path.basename(fname))[0] + '.png'
        out_path = os.path.join(args.output, out_name)

        try:
            with open(fpath, 'rb') as f:
                data = f.read()
            render_tek4010(data, args.width, args.height, bg_color, fg_color, out_path)
            print(f"OK: {os.path.basename(fname)} -> {out_path}")
        except Exception as e:
            print(f"ERR: {os.path.basename(fname)}: {e}")


if __name__ == '__main__':
    main()

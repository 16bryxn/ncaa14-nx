from PIL import Image, ImageDraw
names = ['at01876_R16G16B16A16_FLOAT', 'at01899_R10G10B10A2_UNORM', 'at01990_R8G8B8A8_UNORM', 'at02285_B8G8R8A8_UNORM']
sheet = Image.new('RGB', (1280, 720), 'black'); d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    im = Image.open('rdc_out/%s.png' % n).convert('RGB').resize((640, 360))
    x, y = (i % 2) * 640, (i // 2) * 360
    sheet.paste(im, (x, y)); d.rectangle([x, y, x + 260, y + 14], fill='black'); d.text((x + 3, y + 2), n, fill='yellow')
sheet.save('rdc_events.png'); print('ok')

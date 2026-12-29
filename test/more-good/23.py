while True:
    tag = f.read(4)
    if tag.decode('ascii') == 'IEND': break
async for msg in ws:
    print(msg.decode())

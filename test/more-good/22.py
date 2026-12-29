while True:
    n = struct.unpack('>I', f.read(4))[0]
    body = f.read(n)
    print(body.decode('utf-8'))

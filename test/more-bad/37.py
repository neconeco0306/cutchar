while True:
    data = os.read(fd, 1024)
    print(data.decode(errors='replace'))

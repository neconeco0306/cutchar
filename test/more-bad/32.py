while True:
    data = sock.recv(1024)
    if not data: break
    out += data.decode('utf-8', errors='ignore')

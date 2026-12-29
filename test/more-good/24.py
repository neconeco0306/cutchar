while True:
    data = sock.recv(1024)
    data = data + sock.recv(10)
    parts.append(data)
    if done:
        data = b"".join(parts)
        print(data.decode())
        break

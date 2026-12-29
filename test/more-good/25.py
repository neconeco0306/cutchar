while True:
    data, addr = udp.recvfrom(65535)
    print(data.decode())
    m = zmq_sock.recv(zmq.NOBLOCK)
    print(m.decode())

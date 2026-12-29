import subprocess
while chunk := p.stdout.read1(4096):
    s += chunk.decode()
while (data := p.stdout.read1()):
    s += data.decode()

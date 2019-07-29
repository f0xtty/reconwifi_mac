#!/usr/bin/python3

import subprocess
import os
import signal
import time
import select

#Cambiarlo si prefieren
interface = "wlan0"
mac = "00:11:22:33:44:55"
file = "recon"

#no cambiar
file_log = file+"_logs.txt"
file_csv = file+"-01.csv"
file_cap = file+"-01.cap"

def stop_monitor():
        os.system("ifconfig "+interface+" down && iwconfig "+interface+" mode managed && ifconfig "+interface+" up")

def start_monitor():
        os.system("ifconfig "+interface+" down && iwconfig "+interface+" mode monitor && ifconfig "+interface+" up")

def cmd(command):
        out = subprocess.Popen(command, stdout=subprocess.PIPE, shell=True, preexec_fn=os.setsid)
        return out

def recon_start():
	stop_monitor()
	start_monitor()
	cmd("rm "+file+"-*.cap 2>/dev/null")
	cmd("rm "+file_csv+" 2>/dev/null")
	cmd("rm "+file_log+" 2>/dev/null")


def recon_stop():
	stop_monitor()
	cmd("rm "+file+"-*.cap 2>/dev/null")
	cmd("rm "+file_csv+" 2>/dev/null")
	cmd("rm "+file_log+" 2>/dev/null")

def read_log():
	global f_o
	f = subprocess.Popen(['tail','-F',file_log],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
	p = select.poll()
	p.register(f.stdout)
	output = False
	found = False
	discovery = False
	i = 0
	while True:
		if p.poll(1):
			line = f.stdout.readline().decode('utf-8')
			if line:
				#Mostrar todos los logs generados si la linea no esta vacia
#				print(line)
				pass
			if mac.lower() in line:
				if output:
					#Mostrar logs que coincidan
					print(line)
				if discovery:
					discover = subprocess.Popen(["grep",mac.upper(),file_csv,"|","grep","WPA"],stderr=subprocess.PIPE,stdout=subprocess.PIPE)
					out, err = discover.communicate()
					found = out.decode('utf-8')
					#Mac localizada entre -20 y -3
					connected = found[-20:-3]
					ap = subprocess.Popen(["grep",connected.upper(),file_csv],stderr=subprocess.PIPE,stdout=subprocess.PIPE)
					out, err = ap.communicate()
					ap_nombre=out[:out.index(b'\r\n')-2][len(out[:out.index(b'\r\n')-2][::-1])-out[:out.index(b'\r\n')-2][::-1].index(b',')+1:].decode('utf-8')
					print(mac.upper()+" esta conectado a: "+ap_nombre+" ["+connected+"]")
					opc = input("Continuar?[y/N]")
					if opc == 'y' or opc == 'Y':
						discovery = True
					else:
						discovery = False
						break
				else:
					print("Mac encontrada\nOutput: \n"+line)
				if not found:
					opc = input("Seguir? [y/N]: ")
					if opc == 'y' or opc == 'Y':
						found = True
						opc = input("Mostrar paquetes? [y/N]: ")
						if opc == 'y' or opc == 'Y':
							output = True
						else:
							output = False
						opc = input("Intentar ver a que red esta conectado? [y/N]: ")
						if opc == 'y' or opc == 'Y':
							discovery = True
						else:
							discovery = False
					else:
						print("\nVolviendo interfaz a modo managed")
						recon_stop()
						break

	f_o.close()
	return

def cmd_kill(proc):
	os.killpg(os.getpgid(proc.pid), signal.SIGTERM)

def airodump():
	return subprocess.run("airodump-ng --output-format csv,pcap -w "+file+" "+interface+" >/dev/null 2>/dev/null &",shell=True,check=False)

def tail_tcpdump():
	global f_o
	f_o = open(file_log, "w")
	return subprocess.run("tail -c +1 -f "+file_cap+" | tcpdump -l -r - > "+file_log+" 2>/dev/null &",shell=True,check=False)

def main():
	try:
		print("Iniciando modo monitor")
		recon_start()
		print("Lanzando airodump-ng en segundo plano")
		air_o = airodump()
		time.sleep(1.5)
		print("'Traduciendo' airodump-ng con tcpdump y Tail en segundo plano")
		tcp_d = tail_tcpdump()
		print("Leyendo logs generados")
		read_log()
	except Exception as e:
		print("Error o cancelado, poniendo la tarjeta de red en modo managed\n"+str(e))
		try:
			cmd_kill(tcp_d)
			cmd_kill(air_o)
		except:
			pass
		recon_stop()


main()

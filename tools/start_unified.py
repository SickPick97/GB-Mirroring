"""One entry point for boot and capture; reports belong to the same session."""
import sys,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
from link_bench import Log
from sd_video_viewer import main
if __name__=='__main__':
 folder=ROOT/'dist/emerald-reports';folder.mkdir(parents=True,exist_ok=True)
 log_path=folder/('avvio-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.txt')
 with log_path.open('w',encoding='utf-8') as f:
  original=sys.stdout;sys.stdout=Log(original,f)
  try:
   from check_portable import main as check
   check()
   print('Pico: firmware UNIFIED 0.8.1 (dist/gbmirroring-unified-v0.8.1.uf2), necessario per il programma 0.17.0. Con lo 0.7.0 scegli S (stabile 0.13.0).')
   answer=input('INVIO per multiboot 0.17.0 (GBA acceso SENZA cartuccia); S per il residente stabile 0.13.0; P per il precedente 0.16.0; R per riprendere; B per la baseline 0.11.0: ').strip().lower()
   if answer not in ('','r','b','s','p'):raise SystemExit('Scelta non riconosciuta; nessun trasferimento avviato.')
   # R goes on with the program loaded last: the PC side is a different one for each
   last=folder/'ultimo-programma.txt';program=answer
   if answer=='r':program=last.read_text().strip() if last.is_file() else ''
   else:last.write_text(answer)
   result=main(emerald=True,unified=True,resume=answer=='r',log_path=log_path,baseline=program=='b',stable=program=='s',replica=program=='')
  finally:sys.stdout=original
 sys.exit(result)

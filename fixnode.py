from pathlib import Path  
p=Path('Node-RED Flows.json')  
text=p.read_text(encoding='utf-8')  
old='msg.notifications = notifications;\nreturn msg;'  
new='msg.notifications = notifications;\nmsg.payload = notifications;\nreturn msg;'  
print('found' if old in text else 'not found')  
text=text.replace(old,new,1)  
p.write_text(text,encoding='utf-8')  
print('done')  

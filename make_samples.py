# Builds two tiny sample "textbooks" (one per school) + a student diagram. Run once.
import os, subprocess, textwrap
from PIL import Image, ImageDraw
BOOKS = {
 "greenfield": ("Grade8_Physics.pdf", """Chapter 2: Motion

2.1 Speed and Velocity
Speed tells us how fast an object moves. Speed = distance / time. A car that travels 120 km in 2 hours has a speed of 60 km/h.
Velocity is speed in a given direction. Two cars with the same speed can have different velocities if they travel in different directions.

2.2 Acceleration
Acceleration is the rate at which velocity changes. Acceleration = (final velocity - initial velocity) / time. If a cyclist goes from 2 m/s to 8 m/s in 3 seconds, the acceleration is 2 m/s squared.

2.3 Velocity-Time Graphs
On a velocity-time graph, time is on the horizontal axis and velocity on the vertical axis. The slope of the line is the acceleration. A flat horizontal line means constant velocity (zero acceleration). The area under the line equals the distance travelled.

Chapter 3: Newton's Laws

3.1 First Law
An object stays at rest or keeps moving at constant velocity unless a net force acts on it. This property is called inertia.

3.2 Second Law
Force = mass x acceleration (F = ma). A 5 kg trolley pushed with a net force of 10 N accelerates at 2 m/s squared.

3.3 Third Law
For every action there is an equal and opposite reaction. When you push a wall, the wall pushes back on you with the same force.
"""),
 "riverside": ("Grade8_Biology.pdf", """Chapter 1: Cells

1.1 The Cell
The cell is the basic unit of life. Plant and animal cells have a nucleus, cytoplasm and a cell membrane. Plant cells also have a cell wall and chloroplasts.

Chapter 4: Photosynthesis

4.1 What Is Photosynthesis
Photosynthesis is the process by which green plants make glucose using light energy. It takes place in the chloroplasts, which contain chlorophyll.

4.2 The Equation
Carbon dioxide + water, in the presence of light and chlorophyll, gives glucose + oxygen. Carbon dioxide enters through the stomata and water is absorbed by the roots.

4.3 Limiting Factors
The rate of photosynthesis depends on light intensity, carbon dioxide concentration and temperature. If one of these is in short supply it limits the rate, even when the others are plentiful.
"""),
}
for school,(name,text) in BOOKS.items():
    d=f"schools/{school}/books"; os.makedirs(d,exist_ok=True)
    open("/tmp/_b.txt","w").write("\n".join(textwrap.fill(p,70) for p in text.split("\n")))
    open(f"{d}/{name}","wb").write(subprocess.run(["cupsfilter","/tmp/_b.txt"],capture_output=True).stdout)
# student's diagram: a velocity-time graph (flat, ramp up, flat, ramp down)
im=Image.new("RGB",(640,420),"white"); g=ImageDraw.Draw(im)
g.line([(70,350),(600,350)],fill="black",width=3); g.line([(70,350),(70,40)],fill="black",width=3)
g.text((300,385),"Time (s)",fill="black"); g.text((8,190),"Velocity\n(m/s)",fill="black")
pts=[(70,350),(190,350),(300,130),(450,130),(570,350)]
g.line(pts,fill="blue",width=4)
for x,l in [(190,"2"),(300,"4"),(450,"8"),(570,"10")]: g.text((x-3,356),l,fill="black")
for y,l in [(130,"12"),(240,"6")]: g.text((45,y-5),l,fill="black"); g.line([(66,y),(74,y)],fill="black",width=2)
im.save("student_graph.png")
print("samples ok")

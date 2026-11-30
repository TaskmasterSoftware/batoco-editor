#DSuper Breakout
#!dfile:      \>:\::\:: \:: \:: \::\::\:< \::\::\:: \::\::\:<
#!dfile:      \::   \:: \:: \:: \:: \::   \:: \::
#!dfile:      \<:\::\:< \:: \:: \::\::  \::\::  \::\::
#!dfile:        \:: \:: \:: \::   \::   \:: \::
#!dfile:      \::\::\:> \<:\::\:> \::   \::\::\:: \:: \::
#!dfile:
#!dfile:\::\::\:< \::\::\:< \::\::\:: \>:\::\:< \:: \:: \>:\::\:< \:: \:: \::\::\::
#!dfile:\:: \:: \:: \:: \::   \:: \:: \:: \:: \:: \:: \:: \::  \::
#!dfile:\::\::  \::\::  \::\::\:: \::\::\:: \::\::  \:: \:: \:: \::  \::
#!dfile:\:: \:: \:: \:: \::   \:: \:: \:: \:: \:: \:: \:: \::  \::
#!dfile:\::\::\:> \:: \:: \::\::\:: \:: \:: \:: \:: \<:\::\:> \<:\::\:>  \::
#!dfile:
#!dfile:the exciting new game for the 
#!dfile:Lambda 8300,Futura 8300,PC 8300
#!dfile:Your Computer,IQ 8300,Basic 2000
#!dfile:Basic 3000,PC 2000,DEF 3000   
#!dfile:NF330,Power 3000,Marathon 32K
#!dfile:
#!dfile:Play using cursor keys B and N
#!dfile:
#!dfile:Type RUN and NEWLINE to start

gosub @setupvars
gosub @drawboard
gosub @drawblocks
gosub @buildpaddle
gosub @drawpaddle

#main game loop starts here
@gameloop:
let k$=inkey$
#move left
if k$="B" then gosub @left
#move right
if k$="N" then gosub @right
gosub @drawball
goto @gameloop

@left:
if y=0 then return
print at 21,y+w;" "
Let y=y-1
gosub @drawpaddle
return

@right:
if y+w = 29 then return
print at 21,y;" "
let y=y+1
gosub @drawpaddle
return

@drawball:
if nx = 21 then gosub @lostlife
let nx = bx + vx
let ny = by + vy
#before moving ball check for collision at next location
#if collided with bat check where
if nx = 20 then gosub @checkpaddle
if l=0 then goto @endgame
#if collided with side wall reverse vx
if ny = 2 then let vy=-vy
if ny = 29 then let vy=-vy
#if collided with ceiling reverse vx and vy
if nx = 7 then let vx=-vx
#if new x is lower than 16 check if there is a block in the D_FILE
#if there is a block destroy block and reverse vx
if nx <16 then gosub @checkblock
print at bx,by;" "
let bx = nx
let by = ny

ink 4
print at bx,by;"o"
return

@checkpaddle:
if ny>=y and ny<=((y+w)+2) then let vx=-vx
# change vy depending on where hit
if ny=y then let vy=-1
if ny=y+1 then let vy=-0.5
if ny=y+2 then let vy=-0.25
if ny=y+w then let vy=1
if ny=y+w-1 then let vy=0.5
if ny=y+w-2 then let vy=0.25
return

@checkblock:
#ignore ceiling hit
if nx = 7 then return
let D=16510+((nx*33)+ny)
LET b = PEEK d
if b = CHR$ " " then return
#if we are here we hit a block
SOUND 10,10
let s=s+1
print at 2,11;s
let vx=-vx
return

@buildpaddle:
b$=" "
for a=0 to w
b$ = B$+"\::"
next a
b$ = B$+" "
return

@drawpaddle:
ink 1
print at 21,y;b$
ink 7
return

@blankpaddle:
for a=y to y+w
print at 21,a;" "
next a
return

@lostlife:
SOUND 10,10
gosub @blankpaddle
let l=l-1
print at 2,27;l
r=int (rnd*2)
let y=13
let w=4
let nx=19
let bx=20
let ny=15
let by=14+r
let vx=-1
let vy=1
if r=1 then let vy=1
gosub @drawpaddle
return

#DRAW BOARD
@drawboard:
fast
ink 4
print at 0,1;"\>:\::\::\::\::\::\::\::\::\::\::\::\::\:<  \>:\::\::\::\::\::\::\::\::\::\::\::\::\:<"
print at 1,1;"\::"
print at 1,14;"\::  \::"
print at 1,30;"\::"
print at 2,1;"\:: SCORE =    \::  \:: LIVES =    \::"
print at 3,1;"\::"
print at 3,14;"\::  \::"
print at 3,30;"\::"
print at 4,1;"\<:\::\::\::\::\::\::\::\::\::\::\::\::\:>  \<:\::\::\::\::\::\::\::\::\::\::\::\::\:>"
print at 2,11;s
print at 2,27;l
ink 2
print at 6,1;"\>:"
for a = 2 to 29
print at 6,a;"\::"
next a
print at 6,30;"\:<"
for a = 7 to 20
for b = 1 to 30 step 29
print at a,b;"\::"
next B
next a
slow
return

@drawblocks:
fast
Let i=3
for a=7 to 15
let z=int((rnd*27)+2)
ink i
let i=i+1
if i=8 then let i=3
for b=2 to 29
if not z=b then print at a,b;"\::"
if z=b then gosub @magicblock
next B
next a
slow
pause 10
return

@setupvars:
#y = paddle y co-ord
#w = paddle width
#bx,by = ball co-ords
#vx,vy = ball vector
rand
r=int (rnd*2)
let y=13
let w=4
let nx=19
let bx=20
let ny=15
let by=14+r
let vx=-1
let vy=1
if r=1 then let vy=1
let l=5
let s=0
return

@endgame:
#Play sad music
Print at 9,11;"          "
print at 10,11;" YOU LOST "
print at 11,11;"          "
print at 12,3;"                        "
print at 13,3;" press anykey to replay "
print at 14,3;"                        "
PAUSE 32767
gosub @setupvars
gosub @drawblocks
goto @gameloop

@magicblock:
let z=INT((RND*4)+1)
if z=1 then print at a,b;"\!:"
if z=2 then print at a,b;"\]["
if z=3 then print at a,b;"\)("
if z=4 then print at a,b;"\##"
return

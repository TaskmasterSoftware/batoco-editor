#!dfile:
#!dfile: **  *  **  * * ***   *  **   *
#!dfile:*   * * * * * * *  * * * * * * *
#!dfile:*   * * **   *  ***  *** **  ***
#!dfile:*   * * *    *  *  * * * * * * *
#!dfile: **  *  *    *  ***  * * * * * *
#!dfile:
#!dfile:       ..                     
#!dfile:   .-======-.                 
#!dfile:  .==+:==+===-=---            
#!dfile:  .=+++=++++==+==++=+++=+===: 
#!dfile:   -==++==:=++=+=+=+++=+=+++-.
#!dfile:     ...:==+++++=====:-=+====.
#!dfile:        :==++==-===-=-===+===.
#!dfile:         .-+++-:====-.==+==-. 
#!dfile:          .-==:        :=+=.  
#!dfile:           .-:          :=-.  
#!dfile:           .-.           -    
#!dfile:
#!dfile:   TYPE RUN AND PRESS NEWLINE


# List of variables
# L = Lair number
# S = Score
# SC = Scale
# TL = TL
# CT = CurrentTime
# TS = TimerStart
# GC = GenuineCabybara
# IC = InkColour
# CC = Capybarachoice
# CD = CapyCountdown
# GX&GY = Location of genuine Capybara
# CX&CY = Location of cursor


@beginhere:
#!machine-sub-type:SPECTRUM
DEF FN t()=INT ((65536*PEEK 23674+256*PEEK 23673+PEEK 23672)/50): REM number of seconds since computer start
#!end-machine:
# REM INTRO unashamedly nicked from Dave Hughes Director CGC 2024, bacause I was too lazy to make a start on a blank page
# REM The rest is mine, honest Sir.
GO SUB @intro
# REM variables
LET L=1
LET S=0
@nextround:
# REM Draw Board
GO SUB @drawboard
# REM Game Loop
@gameloop:
#!machine-sub-type:SPECTRUM
IF INT (PEEK 23658/8)=2*INT (INT (PEEK 23658/8)/2) THEN RANDOMIZE USR 4317: REM Turn capslock on
#!end-machine:
LET A$=INKEY$
IF A$="O" THEN GO SUB @left
IF A$="P" THEN GO SUB @right
IF A$="Q" THEN GO SUB @up
IF A$="A" THEN GO SUB @down
# REM Space seems to equal break on Lambda
#!machine-sub-type:SPECTRUM
IF INKEY$=" " THEN IF GX=CX AND GY=CY THEN GO TO @select
#!end-machine:
#!machine-sub-type:ZX81
IF INKEY$="M" THEN IF GX=CX AND GY=CY THEN GO TO @select
#!end-machine:
#!machine-sub-type:SPECTRUM
LET CT=FN t()
#!end-machine:
#!machine-sub-type:ZX81
LET CT=INT ((65536*PEEK 16437+256*PEEK 16436)/50)
#!end-machine:
#!machine-sub-type:SPECTRUM
IF CT>TS THEN LET TS=CT: PRINT AT TL,25; INK 1;"\m\n\n\n\o": BEEP 0.10,22: LET TL=TL+1
#!end-machine:
#!machine-sub-type:ZX81
IF CT>TS THEN LET TS=CT
PRINT AT TL,25;"     "
LET TL=TL+1
#!end-machine:

#!machine:Lambda2,NF300
SOUND 10,10
#!end-machine:
IF TL>21 THEN GO TO @lost
GO TO @gameloop
# REM End of game loop
STOP

@drawcursor:
# REM
#!machine:Lambda2,NF300
PRINT AT CX,CY; "\':\.."
LET A = PEEK (16510+(((CX+1)*33)+CY))
PRINT AT CX+1,CY; CHR$ A
LET A = PEEK (16510+(((CX+1)*33)+CY+1))
PRINT AT CX+1,CY+1; CHR$ A
RETURN
#!end-machine:

#!machine:Lambda
LET P=16510
#!end-machine:
#!machine:ZX81
LET P=PEEK 16396+256*PEEK 16397
LET P=P+1
#!end-machine:
#!machine:Lambda,ZX81
LET A = PEEK (P+((CX*33)+CY))
IF A<128 THEN LET A=A+128
IF A>128 THEN LET A=A-128
 PRINT AT CX,CY; CHR$  A
LET A = PEEK (P+((CX*33)+CY+1))
IF A<128 THEN LET A=A+128
IF A>128 THEN LET A=A-128
PRINT AT CX,CY+1; CHR$ A
LET A = PEEK (P+(((CX+1)*33)+CY))
IF A<128 THEN LET A=A+128
IF A>128 THEN LET A=A-128
PRINT AT CX+1,CY; CHR$ A
LET A = PEEK (P+(((CX+1)*33)+CY+1))
IF A<128 THEN LET A=A+128
IF A>128 THEN LET A=A-128
PRINT AT CX+1,CY+1; CHR$ A
RETURN
#!end-machine:


# REM move up
@up:
#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 0;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:


#!machine:Lambda2,NF300
INK 7
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:

LET CX=CX-3
IF CX<MinX THEN LET CX=MaxX

#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 2;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
INK 5
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:
#!machine:Lambda2,NF300
INK 7
#!end-machine:

RETURN

@down:
# REM move down
#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 0;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
INK 7
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:

LET CX=CX+3
IF CX>MaxX THEN LET CX=MinX

#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 2;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
INK 5
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:
#!machine:Lambda2,NF300
INK 7
#!end-machine:


RETURN
@left:
# REM move left
#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 0;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:
#!machine:Lambda2,NF300
INK 7
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:

LET CY=CY-3
IF CY<MinY THEN LET CY=MaxY

#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 2;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
INK 5
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:
#!machine:Lambda2,NF300
INK 7
#!end-machine:


RETURN
@right:
# REM move right
#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 0;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:
#!machine:Lambda2,NF300
INK 7
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:
LET CY=CY+3
IF CY>MaxY THEN LET CY=MinY

#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 2;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
INK 5
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:

#!machine:Lambda2,NF300
INK 7
#!end-machine:


RETURN

#!machine-sub-type:SPECTRUM
@intro:
POKE 23739,244
BORDER 3: BRIGHT 0: PAPER 3: INK 0: CLS
PRINT AT 0,12; PAPER 7; BRIGHT 1;"          ";AT 1,12;" COPYBARA ";AT 2,12;"          ";

#!end-machine:
#!machine-sub-type:ZX81
PRINT AT 0,12;"          "
PRINT AT 1,12;" COPYBARA "
PRINT AT 2,12;"          "
#!end-machine:
PRINT AT 4,0;"The EVIL Dr Genome has struck.  Under cover of darkness he creptinto your zoo and kidnapped yourprize capybara Cliff."
PRINT
#!machine-sub-type:SPECTRUM
BEEP 1,3
#!end-machine:
#!machine:Lambda2,NF300
MUSIC "%D<20"
#!end-machine:
PRINT "That would be bad enough but he has now started cloning it to   sell copies globally to petting zoos. He MUST be stopped."
PRINT
#!machine-sub-type:SPECTRUM
BEEP 1,0
PRINT "You will visit multiple cloning sites. using keys O,P,Q,A and   SPACE locate and select your    original capybara before time   runs out."
#!end-machine:
#!machine:Lambda2,NF300
MUSIC "C<20"
#!end-machine:
#!machine-sub-type:ZX81
PRINT "You will visit multiple cloning sites. using keys O,P,Q,A and   M locate and select your        original capybara before time   runs out"
#!end-machine:
PRINT
#!machine-sub-type:SPECTRUM
BEEP 2,6
#!end-machine:
#!machine:Lambda2,NF300
MUSIC "%F<30"
#!end-machine:
PRINT "BEWARE! time gets shorter the"
PRINT "closer you get to beating him."
#!machine-sub-type:SPECTRUM
BEEP 0.5,12: PAUSE 2: BEEP 0.5,12
OVER 0: PLOT 96,175: DRAW 79,0: DRAW 0,-23: DRAW -79,0: DRAW 0,23
PAUSE 0
#!end-machine:
#!machine:Lambda2,NF300
MUSIC "C5"
PAUSE 2
MUSIC "C5"
#!end-machine:
#!machine-sub-type:ZX81
PAUSE 32767
CLS
#!end-machine:
#!machine-sub-type:SPECTRUM
PAPER 7: INK 0: BORDER 7: CLS : PRINT AT 0,10;"THE CAPYBARAS";AT 3,8;"\a\e";AT 4,8;"\f\h Your Cabybara";

PRINT AT 6,8;"\b\e"
PRINT AT 7,8;"\f\h Capybara Clone 1"
PRINT AT 9,8;"\c\e"
PRINT AT 10,8;"\f\h Capybara Clone 2"
PRINT AT 12,8;"\d\e"
PRINT AT 13,8;"\f\h Capybara Clone 3"
PRINT AT 15,8;"\a\e"
PRINT AT 16,8;"\g\h Capybara Clone 4"
#!end-machine:
#!machine-sub-type:ZX81
PRINT AT 0,10;"THE CAPYBARAS"
PRINT AT 3,8;"\':\.."
PRINT AT 4,8;"\.'\.' Your Cabybara"
PRINT AT 6,8;"\':\.."
PRINT AT 7,8;"\.'\'. Capybara Clone 1"
PRINT AT 9,8;"\':\.."
PRINT AT 10,8;"\ :\'. Capybara Clone 2"
PRINT AT 12,8;"\':\.."
PRINT AT 13,8;"\.'\ : Capybara Clone 3"
PRINT AT 15,8;"\':\.."
PRINT AT 16,8;"\ :\ : Capybara Clone 4"
#!end-machine:

#!machine-sub-type:SPECTRUM
PAUSE 0
#!end-machine:
#!machine-sub-type:ZX81
PAUSE 32767
#!end-machine:
RETURN

@drawboard:
# REM draw screen
#!machine-sub-type:SPECTRUM
PAPER 1: BORDER 1: CLS : PRINT AT 0,5; INK 0; PAPER 6;"Cloning Site Number: ";L;
#!end-machine:
#!machine-sub-type:ZX81
CLS
PRINT AT 0,5;"Cloning Site Number: ";L;
#!end-machine:
# REM Draw Timer
LET TL=L+1
#!machine-sub-type:SPECTRUM
LET IC=2
#!end-machine:
#!machine:Lambda2,NF300
LET IC=4
#!end-machine:
FOR x=21 TO TL STEP -1
#!machine-sub-type:SPECTRUM
IF x=19 THEN LET IC=6
IF x=12 THEN LET IC=4
PRINT AT X,25; INK IC;"\m\n\n\n\o"
#!end-machine:
#!machine:Lambda2,NF300
IF x=19 THEN LET IC=6
IF x=12 THEN LET IC=2
INK IC
#!end-machine:
#!machine-sub-type:ZX81
PRINT AT X,25; "\::\::\::\::\::"
#!end-machine:
NEXT x
#!machine:Lambda2,NF300
INK 7
#!end-machine:
# REM draw copybaras
#!machine-sub-type:SPECTRUM
IF L>6 THEN LET SC=6: LET MinX=2: LET MinY=3: LET GC=INT (RND*49)
IF L<7 THEN LET SC=4: LET MinX=5: LET MinY=6: LET GC=INT (RND*15)
IF L<4 THEN LET SC=2: LET MinX=8: LET Miny=9: LET GC=INT (RND*9)
LET CX=MinX: LET CY=MinY: LET MaxX=MinX+(3*SC): LET MaxY=MinY+(3*SC)
#!end-machine:
#!machine-sub-type:ZX81
IF L>6 THEN LET SC=6
IF L>6 THEN LET MinX=2
IF L>6 THEN LET MinY=3
IF L>6 THEN LET GC=INT (RND*49)
IF L<7 THEN LET SC=4
IF L<7 THEN LET MinX=5
IF L<7 THEN LET MinY=6
IF L<7 THEN LET GC=INT (RND*15)
IF L<4 THEN LET SC=2
IF L<4 THEN LET MinX=8
IF L<4 THEN LET Miny=9
IF L<4 THEN LET GC=INT (RND*9)
LET CX=MinX
LET CY=MinY
LET MaxX=MinX+(3*SC)
LET MaxY=MinY+(3*SC)
#!end-machine:
LET CD=0
FOR X=MinX TO MaxX STEP 3
FOR Y=MinY TO MaxY STEP 3
LET CC=INT (RND*4)
#!machine-sub-type:SPECTRUM
IF CD=GC THEN LET CC=4: LET GX=X: LET GY=Y
#!end-machine:
#!machine-sub-type:ZX81
IF CD=GC THEN LET CC=4
IF CD=GC THEN LET GX=X
IF CD=GC THEN LET GY=Y
#!end-machine:
# REM DRAW CAPYBARA
GO SUB @drawcapybaras
LET CD=CD+1
NEXT Y
NEXT X
# REM start timer
#!machine-sub-type:SPECTRUM
LET TS=FN t()
#!end-machine:
#!machine-sub-type:ZX81
LET TS=INT ((65536*PEEK 16437+256*PEEK 16436)/50)
#!end-machine:
# REM draw cursor
#!machine-sub-type:SPECTRUM
PRINT AT CX,CY; INK 2; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:
#!machine:LAMBDA2,NF300
INK 5
#!end-machine:
#!machine-sub-type:ZX81
GOSUB @drawcursor
#!end-machine:
#!machine:LAMBDA2,NF300
INK 7
#!end-machine:
RETURN
# REM routine to draw copybara, v=variation, x,y=location
@drawcapybaras:
#!machine-sub-type:SPECTRUM
IF CC=4 THEN PRINT AT x,y; INK 0; PAPER 7;"\a\e";AT x+1,y;"\f\h"
IF CC=1 THEN PRINT AT x,y; INK 0; PAPER 7;"\b\e";AT x+1,y;"\f\h"
IF CC=2 THEN PRINT AT x,y; INK 0; PAPER 7;"\c\e";AT x+1,y;"\f\h"
IF CC=3 THEN PRINT AT x,y; INK 0; PAPER 7;"\d\e";AT x+1,y;"\f\h"
IF CC=0 THEN PRINT AT x,y; INK 0; PAPER 7;"\a\e";AT x+1,y;"\g\h"
#!end-machine:
#!machine-sub-type:ZX81
IF CC=4 THEN PRINT AT x,y; "\':\.."
IF CC=4 THEN PRINT AT x+1,y;"\.'\.'"
IF CC=1 THEN PRINT AT x,y; "\':\.."
IF CC=1 THEN PRINT AT x+1,y;"\.'\'."
IF CC=2 THEN PRINT AT x,y; "\':\.."
IF CC=2 THEN PRINT AT x+1,y;"\ :\'."
IF CC=3 THEN PRINT AT x,y; "\':\.."
IF CC=3 THEN PRINT AT x+1,y;"\.'\ :"
IF CC=0 THEN PRINT AT x,y; "\':\.."
IF CC=0 THEN PRINT AT x+1,y;"\ :\ :"
#!end-machine:
RETURN

# REM You lost
@lost:
#!machine-sub-type:SPECTRUM
PAPER 2: BORDER 2: INK 0: CLS
BEEP 2,2
PRINT AT 2,11; FLASH 1;"YOU LOST!"
#!end-machine:
#!machine-sub-type:ZX81
CLS
PRINT AT 2,11;"YOU LOST!"
#!end-machine:
PRINT AT 4,0;"The EVIL Dr Genome will now"
PRINT "flood petting zoos all over the world with replica capybaras."'
PRINT "Worse still is the fact you will"
PRINT "never see your beloved capybara Cliff EVER again!"
PRINT
PRINT "You scored: ";S;
#!machine-sub-type:SPECTRUM
PAUSE 0
#!end-machine:
#!machine-sub-type:ZX81
PAUSE 32767
CLS
#!end-machine:
GO TO @beginhere

# REM You win this round
@select:
LET S=S+(21-TL)
#!machine-sub-type:SPECTRUM
PAPER 4: BORDER 4: INK 0: CLS
BEEP 0.5,20: BEEP 0.5,22: BEEP 0.5,24
#!end-machine:
#!machine:Lambda2,NF300
MUSIC "C>1D>1E>1"
#!end-machine:
IF L=10 THEN GO TO @winnerwinner
#!machine-sub-type:SPECTRUM
PRINT AT 2,4; FLASH 1;"YOU WON! (this round)"
#!end-machine:
#!machine-sub-type:ZX81
CLS
PRINT AT 2,4; "YOU WON! (this round)"
#!end-machine:
PRINT AT 4,0;"Just as you are about to leave"
PRINT "with Cliff, Dr Genome runs in"
PRINT "and grabs him before dashing off"
PRINT "to his new cloning site."
PRINT
PRINT "Well done! You have bloodied Dr"
PRINT "Genome's nose, but he is far"
PRINT "from beaten yet."
PRINT
PRINT "GO GET HIM! (again)"''
PRINT "Current score: ";S
#!machine-sub-type:SPECTRUM
PAUSE 0
#!end-machine:
#!machine-sub-type:ZX81
PAUSE 32767
#!end-machine:
LET L=L+1
GO TO @nextround
# REM You win this
#!machine-sub-type:SPECTRUM
@winnerwinner:
PRINT AT 2,10; FLASH 1;"YOU WON!"
#!end-machine:
#!machine-sub-type:ZX81
CLS
PRINT AT 2,10;"YOU WON!"
#!end-machine:
PRINT AT 4,0;"The EVIL Dr Genome has run out"
PRINT "of cloning sites. He slumps in"
PRINT "the corner and bursts into tears"
PRINT
PRINT "You and Cliff leave him there"
PRINT "and head for the local curry"
PRINT "house to celebrate."
PRINT
PRINT "Your final score is: ";S
#!machine-sub-type:SPECTRUM
PAUSE 0
#!end-machine:
#!machine-sub-type:ZX81
PAUSE 32767
CLS
#!end-machine:
GO TO @beginhere
#!machine-sub-type:SPECTRUM
@speccystarthere:
FOR a=USR "\a" TO USR "\a"+119
READ b: POKE a,b: NEXT a
# REM heads a-d
DATA 3,12,48,67,128,160,160,152
DATA 3,12,48,67,131,160,160,152
DATA 3,12,48,67,128,128,128,128
DATA 3,12,48,67,128,128,128,158
# REM back of head - E
DATA 96,144,16,32,16,16,16,12
DATA 64,60,4,4,4,2,2,5
DATA 64,60,4,4,4,9,18,37
DATA 2,1,1,1,9,137,153,81
DATA 254,128,128,128,128,128,128,0
DATA 127,1,1,1,1,1,1,0
DATA 0,128,128,128,128,128,128,254
DATA 0,1,1,1,1,1,1,127
# REM timer bar
 DATA 0,63,127,63,0,63,127,63
DATA 0,255,255,255,0,255,255,255
# REM DATA 0,252,254,254,254,254,252,0
DATA 0,252,254,252,0,252,254,252
GO TO @starthere
#!end-machine:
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

#!machine-sub-type:SPECTRUM
#!basic-start:7000
#!end-machine:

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


#!machine-sub-type:SPECTRUM
10 DEF FN t()=INT ((65536*PEEK 23674+256*PEEK 23673+PEEK 23672)/50): REM number of seconds since computer start
#!end-machine:
# REM INTRO unashamedly nicked from Dave Hughes Director CGC 2024, bacause I was too lazy to make a start on a blank page
# REM The rest is mine, honest Sir.
30 GO SUB 425
# REM variables
50 LET L=1
55 LET S=0
# REM Draw Board
60 GO SUB 1000
# REM Game Loop
#!machine-sub-type:SPECTRUM
80 IF INT (PEEK 23658/8)=2*INT (INT (PEEK 23658/8)/2) THEN RANDOMIZE USR 4317: REM Turn capslock on
#!end-machine:
100 LET A$=INKEY$
150 IF A$="O" THEN GO SUB 3600
160 IF A$="P" THEN GO SUB 3900
170 IF A$="Q" THEN GO SUB 3000
180 IF A$="A" THEN GO SUB 3300
# REM Space seems to equal break on Lambda
#!machine-sub-type:SPECTRUM
190 IF INKEY$=" " THEN IF GX=CX AND GY=CY THEN GO TO 5000
#!end-machine:
#!machine-sub-type:ZX81
190 IF INKEY$="M" THEN IF GX=CX AND GY=CY THEN GO TO 5000
#!end-machine:
#!machine-sub-type:SPECTRUM
330 LET CT=FN t()
#!end-machine:
#!machine-sub-type:ZX81
330 LET CT=INT ((65536*PEEK 16437+256*PEEK 16436)/50)
#!end-machine:
#!machine-sub-type:SPECTRUM
331 IF CT>TS THEN LET TS=CT: PRINT AT TL,25; INK 1;"\m\n\n\n\o": BEEP 0.10,22: LET TL=TL+1
#!end-machine:
#!machine-sub-type:ZX81
331 IF CT>TS THEN LET TS=CT
333 PRINT AT TL,25;"     "
335 LET TL=TL+1
#!end-machine:

#!machine:Lambda2,NF300
336 SOUND 10,10
#!end-machine:
340 IF TL>21 THEN GO TO 2000
350 GO TO 70
# REM End of game loop
359 STOP

#!machine-sub-type:SPECTRUM
425 POKE 23739,244
426 BORDER 3: BRIGHT 0: PAPER 3: INK 0: CLS
430 PRINT AT 0,12; PAPER 7; BRIGHT 1;"          ";AT 1,12;" COPYBARA ";AT 2,12;"          ";

#!end-machine:
#!machine-sub-type:ZX81
431 PRINT AT 0,12;"          "
432 PRINT AT 1,12;" COPYBARA "
433 PRINT AT 2,12;"          "
#!end-machine:
440 PRINT AT 4,0;"The EVIL Dr Genome has struck.  Under cover of darkness he creptinto your zoo and kidnapped yourprize capybara Cliff."
441 PRINT
#!machine-sub-type:SPECTRUM
445 BEEP 1,3
#!end-machine:
#!machine:Lambda2,NF300
445 MUSIC "%D<20"
#!end-machine:
450 PRINT "That would be bad enough but he has now started cloning it to   sell copies globally to petting zoos. He MUST be stopped."
451 PRINT
#!machine-sub-type:SPECTRUM
455 BEEP 1,0
460 PRINT "You will visit multiple cloning sites. using keys O,P,Q,A and   SPACE locate and select your    original capybara before time   runs out."
#!end-machine:
#!machine:Lambda2,NF300
455 MUSIC "C<20"
#!end-machine:
#!machine-sub-type:ZX81
460 PRINT "You will visit multiple cloning sites. using keys O,P,Q,A and   M locate and select your        original capybara before time   runs out"
#!end-machine:
461 PRINT
#!machine-sub-type:SPECTRUM
465 BEEP 2,6
#!end-machine:
#!machine:Lambda2,NF300
465 MUSIC "%F<30"
#!end-machine:
470 PRINT "BEWARE! time gets shorter the"
471 PRINT "closer you get to beating him."
#!machine-sub-type:SPECTRUM
475 BEEP 0.5,12: PAUSE 2: BEEP 0.5,12
480 OVER 0: PLOT 96,175: DRAW 79,0: DRAW 0,-23: DRAW -79,0: DRAW 0,23
490 PAUSE 0
#!end-machine:
#!machine:Lambda2,NF300
475 MUSIC "C5"
476 PAUSE 2
477 MUSIC "C5"
#!end-machine:
#!machine-sub-type:ZX81
490 PAUSE 32767
500 CLS
#!end-machine:
#!machine-sub-type:SPECTRUM
500 PAPER 7: INK 0: BORDER 7: CLS : PRINT AT 0,10;"THE CAPYBARAS";AT 3,8;"\a\e";AT 4,8;"\f\h Your Cabybara";

550 PRINT AT 6,8;"\b\e"
560 PRINT AT 7,8;"\f\h Capybara Clone 1"
600 PRINT AT 9,8;"\c\e"
610 PRINT AT 10,8;"\f\h Capybara Clone 2"
650 PRINT AT 12,8;"\d\e"
660 PRINT AT 13,8;"\f\h Capybara Clone 3"
700 PRINT AT 15,8;"\a\e"
710 PRINT AT 16,8;"\g\h Capybara Clone 4"
#!end-machine:
#!machine-sub-type:ZX81
510 PRINT AT 0,10;"THE CAPYBARAS"
520 PRINT AT 3,8;"\':\.."
530 PRINT AT 4,8;"\.'\.' Your Cabybara"
550 PRINT AT 6,8;"\':\.."
560 PRINT AT 7,8;"\.'\'. Capybara Clone 1"
600 PRINT AT 9,8;"\':\.."
610 PRINT AT 10,8;"\ :\'. Capybara Clone 2"
650 PRINT AT 12,8;"\':\.."
660 PRINT AT 13,8;"\.'\ : Capybara Clone 3"
700 PRINT AT 15,8;"\':\.."
710 PRINT AT 16,8;"\ :\ : Capybara Clone 4"
#!end-machine:

#!machine-sub-type:SPECTRUM
800 PAUSE 0
#!end-machine:
#!machine-sub-type:ZX81
800 PAUSE 32767
#!end-machine:
900 RETURN
# REM draw screen
#!machine-sub-type:SPECTRUM
1010 PAPER 1: BORDER 1: CLS : PRINT AT 0,5; INK 0; PAPER 6;"Cloning Site Number: ";L;
#!end-machine:
#!machine-sub-type:ZX81
1010 CLS
1020 PRINT AT 0,5;"Cloning Site Number: ";L;
#!end-machine:
# REM Draw Timer
1025 LET TL=L+1
#!machine-sub-type:SPECTRUM
1030 LET IC=2
#!end-machine:
#!machine:Lambda2,NF300
1030 LET IC=4
#!end-machine:
1040 FOR x=21 TO TL STEP -1
#!machine-sub-type:SPECTRUM
1050 IF x=19 THEN LET IC=6
1060 IF x=12 THEN LET IC=4
1070 PRINT AT X,25; INK IC;"\m\n\n\n\o"
#!end-machine:
#!machine:Lambda2,NF300
1050 IF x=19 THEN LET IC=6
1060 IF x=12 THEN LET IC=2
1065 INK IC
#!end-machine:
#!machine-sub-type:ZX81
1070 PRINT AT X,25; "\::\::\::\::\::"
#!end-machine:
1080 NEXT x

#!machine:Lambda2,NF300
1090 INK 7
#!end-machine:
# REM draw copybaras
#!machine-sub-type:SPECTRUM
1120 IF L>6 THEN LET SC=6: LET MinX=2: LET MinY=3: LET GC=INT (RND*49)
1121 IF L<7 THEN LET SC=4: LET MinX=5: LET MinY=6: LET GC=INT (RND*15)
1122 IF L<4 THEN LET SC=2: LET MinX=8: LET Miny=9: LET GC=INT (RND*9)
1123 LET CX=MinX: LET CY=MinY: LET MaxX=MinX+(3*SC): LET MaxY=MinY+(3*SC)
#!end-machine:
#!machine-sub-type:ZX81
1120 IF L>6 THEN LET SC=6
1121 IF L>6 THEN LET MinX=2
1122 IF L>6 THEN LET MinY=3
1123 IF L>6 THEN LET GC=INT (RND*49)
1124 IF L<7 THEN LET SC=4
1125 IF L<7 THEN LET MinX=5
1126 IF L<7 THEN LET MinY=6
1127 IF L<7 THEN LET GC=INT (RND*15)
1128 IF L<4 THEN LET SC=2
1129 IF L<4 THEN LET MinX=8
1130 IF L<4 THEN LET Miny=9
1131 IF L<4 THEN LET GC=INT (RND*9)
1132 LET CX=MinX
1133 LET CY=MinY
1134 LET MaxX=MinX+(3*SC)
1135 LET MaxY=MinY+(3*SC)
#!end-machine:
1148 LET CD=0
1149 FOR X=MinX TO MaxX STEP 3
1150 FOR Y=MinY TO MaxY STEP 3
1151 LET CC=INT (RND*4)
#!machine-sub-type:SPECTRUM
1152 IF CD=GC THEN LET CC=4: LET GX=X: LET GY=Y
#!end-machine:
#!machine-sub-type:ZX81
1152 IF CD=GC THEN LET CC=4
1153 IF CD=GC THEN LET GX=X
1154 IF CD=GC THEN LET GY=Y
#!end-machine:
# REM DRAW CAPYBARA
1158 GO SUB 1200
1159 LET CD=CD+1
1160 NEXT Y
1170 NEXT X
# REM start timer
#!machine-sub-type:SPECTRUM
1180 LET TS=FN t()
#!end-machine:
#!machine-sub-type:ZX81
1180 LET TS=INT ((65536*PEEK 16437+256*PEEK 16436)/50)
#!end-machine:
# REM draw cursor
#!machine-sub-type:SPECTRUM
1182 PRINT AT CX,CY; INK 2; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:
#!machine:LAMBDA2,NF300
1183  INK 5
#!end-machine:
#!machine-sub-type:ZX81
1184 GOSUB 2510
#!end-machine:
#!machine:LAMBDA2,NF300
1185 INK 7
#!end-machine:
1199 RETURN
# REM routine to draw copybara, v=variation, x,y=location
#!machine-sub-type:SPECTRUM
1200 IF CC=4 THEN PRINT AT x,y; INK 0; PAPER 7;"\a\e";AT x+1,y;"\f\h"
1210 IF CC=1 THEN PRINT AT x,y; INK 0; PAPER 7;"\b\e";AT x+1,y;"\f\h"
1220 IF CC=2 THEN PRINT AT x,y; INK 0; PAPER 7;"\c\e";AT x+1,y;"\f\h"
1230 IF CC=3 THEN PRINT AT x,y; INK 0; PAPER 7;"\d\e";AT x+1,y;"\f\h"
1240 IF CC=0 THEN PRINT AT x,y; INK 0; PAPER 7;"\a\e";AT x+1,y;"\g\h"
#!end-machine:
#!machine-sub-type:ZX81
1200 IF CC=4 THEN PRINT AT x,y; "\':\.."
1205 IF CC=4 THEN PRINT AT x+1,y;"\.'\.'"
1210 IF CC=1 THEN PRINT AT x,y; "\':\.."
1215 IF CC=1 THEN PRINT AT x+1,y;"\.'\'."
1220 IF CC=2 THEN PRINT AT x,y; "\':\.."
1225 IF CC=2 THEN PRINT AT x+1,y;"\ :\'."
1230 IF CC=3 THEN PRINT AT x,y; "\':\.."
1235 IF CC=3 THEN PRINT AT x+1,y;"\.'\ :"
1240 IF CC=0 THEN PRINT AT x,y; "\':\.."
1245 IF CC=0 THEN PRINT AT x+1,y;"\ :\ :"
#!end-machine:
1250 RETURN
# REM You lost
#!machine-sub-type:SPECTRUM
2010 PAPER 2: BORDER 2: INK 0: CLS
2020 BEEP 2,2
2025 PRINT AT 2,11; FLASH 1;"YOU LOST!"
#!end-machine:
#!machine-sub-type:ZX81
2025 CLS
2026 PRINT AT 2,11;"YOU LOST!"
#!end-machine:
2030 PRINT AT 4,0;"The EVIL Dr Genome will now"
2040 PRINT "flood petting zoos all over the world with replica capybaras."'
2050 PRINT "Worse still is the fact you will"
2060 PRINT "never see your beloved capybara Cliff EVER again!"
2070 PRINT
2080 PRINT "You scored: ";S;
#!machine-sub-type:SPECTRUM
2100 PAUSE 0
#!end-machine:
#!machine-sub-type:ZX81
2100 PAUSE 32767
2105 CLS
#!end-machine:
2110 GO TO 30
# REM
#!machine:Lambda2,NF300

#2510 LET A = PEEK (16510+((CX*33)+CY))
#2530 PRINT AT CX,CY; CHR$  A
#2540 LET A = PEEK (16510+((CX*33)+CY+1))
#2550 PRINT AT CX,CY+1; CHR$ A
2530 PRINT AT CX,CY; "\':\.."
2560 LET A = PEEK (16510+(((CX+1)*33)+CY))
2570 PRINT AT CX+1,CY; CHR$ A
2580 LET A = PEEK (16510+(((CX+1)*33)+CY+1))
2590 PRINT AT CX+1,CY+1; CHR$ A
2600 RETURN
#!end-machine:

#!machine:Lambda
2510 LET P=16510
#!end-machine:
#!machine:ZX81
2510 LET P=PEEK 16396+256*PEEK 16397
2511 LET P=P+1
#!end-machine:
#!machine:Lambda,ZX81
2520 LET A = PEEK (P+((CX*33)+CY))
2521 IF A<128 THEN LET A=A+128
2522 IF A>128 THEN LET A=A-128
2530 PRINT AT CX,CY; CHR$  A
2540 LET A = PEEK (P+((CX*33)+CY+1))
2541 IF A<128 THEN LET A=A+128
2542 IF A>128 THEN LET A=A-128
2550 PRINT AT CX,CY+1; CHR$ A
2560 LET A = PEEK (P+(((CX+1)*33)+CY))
2561 IF A<128 THEN LET A=A+128
2562 IF A>128 THEN LET A=A-128
2570 PRINT AT CX+1,CY; CHR$ A
2580 LET A = PEEK (P+(((CX+1)*33)+CY+1))
2581 IF A<128 THEN LET A=A+128
2582 IF A>128 THEN LET A=A-128
2590 PRINT AT CX+1,CY+1; CHR$ A
2600 RETURN
#!end-machine:
# REM move up
#!machine-sub-type:SPECTRUM
3020 PRINT AT CX,CY; INK 0;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:


#!machine:Lambda2,NF300
3020 INK 7
#!end-machine:
#!machine-sub-type:ZX81
3025 GOSUB 2510
#!end-machine:

3030 LET CX=CX-3
3040 IF CX<MinX THEN LET CX=MaxX

#!machine-sub-type:SPECTRUM
3150 PRINT AT CX,CY; INK 2;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
3150 INK 5
#!end-machine:
#!machine-sub-type:ZX81
3160 GOSUB 2510
#!end-machine:
#!machine:Lambda2,NF300
3170 INK 7
#!end-machine:

3200 RETURN
# REM move down
#!machine-sub-type:SPECTRUM
3320 PRINT AT CX,CY; INK 0;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
3320 INK 7
#!end-machine:
#!machine-sub-type:ZX81
3325 GOSUB 2510
#!end-machine:

3330 LET CX=CX+3
3340 IF CX>MaxX THEN LET CX=MinX

#!machine-sub-type:SPECTRUM
3450 PRINT AT CX,CY; INK 2;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
3450 INK 5
#!end-machine:
#!machine-sub-type:ZX81
3460 GOSUB 2510
#!end-machine:
#!machine:Lambda2,NF300
3470 INK 7
#!end-machine:


3500 RETURN
# REM move left
#!machine-sub-type:SPECTRUM
3620 PRINT AT CX,CY; INK 0;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:
#!machine:Lambda2,NF300
3620 INK 7
#!end-machine:
#!machine-sub-type:ZX81
3625 GOSUB 2510
#!end-machine:

3630 LET CY=CY-3
3640 IF CY<MinY THEN LET CY=MaxY

#!machine-sub-type:SPECTRUM
3750 PRINT AT CX,CY; INK 2;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
3750 INK 5
#!end-machine:
#!machine-sub-type:ZX81
3760 GOSUB 2510
#!end-machine:
#!machine:Lambda2,NF300
3770 INK 7
#!end-machine:


3800 RETURN
# REM move right
#!machine-sub-type:SPECTRUM
3920 PRINT AT CX,CY; INK 0;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:
#!machine:Lambda2,NF300
3920 INK 7
#!end-machine:
#!machine-sub-type:ZX81
3925 GOSUB 2510
#!end-machine:
3930 LET CY=CY+3
3940 IF CY>MaxY THEN LET CY=MinY

#!machine-sub-type:SPECTRUM
4050 PRINT AT CX,CY; INK 2;; PAPER 7; OVER 1;"\i\j";AT CX+1,CY;"\k\l"
#!end-machine:

#!machine:Lambda2,NF300
4050 INK 5
#!end-machine:
#!machine-sub-type:ZX81
4060 GOSUB 2510
#!end-machine:

#!machine:Lambda2,NF300
4070 INK 7
#!end-machine:


4100 RETURN
# REM You win this round
5010 LET S=S+(21-TL)
#!machine-sub-type:SPECTRUM
5020 PAPER 4: BORDER 4: INK 0: CLS
5030 BEEP 0.5,20: BEEP 0.5,22: BEEP 0.5,24
#!end-machine:
#!machine:Lambda2,NF300
5030 MUSIC "C>1D>1E>1"
#!end-machine:
5035 IF L=10 THEN GO TO 6000
#!machine-sub-type:SPECTRUM
5040 PRINT AT 2,4; FLASH 1;"YOU WON! (this round)"
#!end-machine:
#!machine-sub-type:ZX81
5040 CLS
5041 PRINT AT 2,4; "YOU WON! (this round)"
#!end-machine:
5050 PRINT AT 4,0;"Just as you are about to leave"
5051 PRINT "with Cliff, Dr Genome runs in"
5052 PRINT "and grabs him before dashing off"
5053 PRINT "to his new cloning site."
5054 PRINT
5060 PRINT "Well done! You have bloodied Dr"
5061 PRINT "Genome's nose, but he is far"
5064 PRINT "from beaten yet."
5065 PRINT
5070 PRINT "GO GET HIM! (again)"''
5080 PRINT "Current score: ";S
#!machine-sub-type:SPECTRUM
5085 PAUSE 0
#!end-machine:
#!machine-sub-type:ZX81
5085 PAUSE 32767
#!end-machine:
5200 LET L=L+1
5500 GO TO 59
# REM You win this
#!machine-sub-type:SPECTRUM
6040 PRINT AT 2,10; FLASH 1;"YOU WON!"
#!end-machine:
#!machine-sub-type:ZX81
6040 CLS
6041 PRINT AT 2,10;"YOU WON!"
#!end-machine:
6050 PRINT AT 4,0;"The EVIL Dr Genome has run out"
6051 PRINT "of cloning sites. He slumps in"
6052 PRINT "the corner and bursts into tears"
6053 PRINT
6060 PRINT "You and Cliff leave him there"
6061 PRINT "and head for the local curry"
6062 PRINT "house to celebrate."
6063 PRINT
6070 PRINT "Your final score is: ";S
#!machine-sub-type:SPECTRUM
6075 PAUSE 0
#!end-machine:
#!machine-sub-type:ZX81
6075 PAUSE 32767
6076 CLS
#!end-machine:
6110 GO TO 30
#!machine-sub-type:SPECTRUM
7000 FOR a=USR "\a" TO USR "\a"+119
7010 READ b: POKE a,b: NEXT a
# REM heads a-d
7030 DATA 3,12,48,67,128,160,160,152
7040 DATA 3,12,48,67,131,160,160,152
7050 DATA 3,12,48,67,128,128,128,128
7060 DATA 3,12,48,67,128,128,128,158
# REM back of head - E
7080 DATA 96,144,16,32,16,16,16,12
7090 DATA 64,60,4,4,4,2,2,5
7100 DATA 64,60,4,4,4,9,18,37
7110 DATA 2,1,1,1,9,137,153,81
7120 DATA 254,128,128,128,128,128,128,0
7130 DATA 127,1,1,1,1,1,1,0
7140 DATA 0,128,128,128,128,128,128,254
7150 DATA 0,1,1,1,1,1,1,127
# REM timer bar
7170 DATA 0,63,127,63,0,63,127,63
7180 DATA 0,255,255,255,0,255,255,255
# REM DATA 0,252,254,254,254,254,252,0
7200 DATA 0,252,254,252,0,252,254,252
7210 GO TO 10
#!end-machine:
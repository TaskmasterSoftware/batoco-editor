1 REM BoozeBattle 2024 v0.27b_241019 RetroWars Updater
2 REM Firelord Quality Games (c) 2024
3 LET wincounter=0
50 CLS: PAPER 5: INK 1: BORDER 0:

100 GOSUB 9000 : REM init game variables

999  REM --- Intro Screen ---
1000 CLS: INK 0
1010 PRINT "WELCOME TO ";FLASH 1;INVERSE 1;PAPER 6;INK 2;"BoozeBattle 2024!";FLASH 0;INVERSE 0;PAPER 7;INK 0
1020 PRINT "------------------------------"
1030 PRINT "A thrilling game of "'"drinks and challenges."
1040 PRINT "Can you outlast your spectrum/friend?"
1050 PRINT 
1060 PRINT
1070 PRINT FLASH 1;PAPER 6;INK 2;"  By Firelord Quality Games"; FLASH 0;PAPER 7;INK 0
1080 PRINT ,"2024"
1090 PRINT "Press any key to start..." : PAUSE 0 : CLS


1100 INPUT  "Would you like to change names? (Y/N)"; q$
1120 IF q$ = "Y" OR q$ = "y" THEN INPUT "Enter your name:" ; N$ :INPUT "Enter friend's name:"; o$ : PRINT : GOTO 1200
1130 LET N$="Player" : PRINT "Keeping default name: "; N$ : PRINT
1170 LET O$="Spectrum" :PRINT "Keeping default opponent's name:";O$ : PRINT


1210 PRINT FLASH 1;INVERSE 1;PAPER 6;INK 2;"BOOZEBATTLE 2024!";FLASH 0;INVERSE 0;PAPER 7;INK 0
1220 PRINT "------------------------------"
1230 PRINT "In this educational & strategy  game, you sit in a tavern with  your friend,";O$;"!"
1240 PRINT "You try to drink as much as you can and outdrink your friend."
1250 PRINT "You must be careful not to      exceed your tolerance , or  you will be disqualified in this category!"
1260 PRINT
1270 PRINT FLASH 1;PAPER 6;INK 2;"  By Firelord Quality Games 2024"; FLASH 0;PAPER 7;INK 0
1280 PRINT "Educational , Strategic "'"& AA Department!"
1290 PRINT "Press any key to start..." : PAUSE 0


5000 REM --- Main game loop ---
5010 FOR n = 1 TO r
5020   CLS
5030   PRINT "ROUND "; n

5040   REM --- Show the drink list ---
5050   PRINT "Drinks Available (Pick 1-16):"
5060   FOR i = 1 TO 16
5070     PRINT i; ". "; D$(i)
5080   NEXT i

5090   REM --- Player selects a drink ---
5100   PRINT "Select your drink (1-16):"
5110   INPUT x
5120   IF x < 1 OR x > 16 THEN PRINT "Invalid choice, try again." : GOTO 5100

5130   REM --- spectrum selects a random drink ---
5140   LET y = INT(RND*16) + 1

5150   REM --- Display the selected drinks ---
5160   CLS
5170   PRINT "Selected Drinks :"
5180   PRINT N$;": ";INVERSE 1;FLASH 1; D$(x);FLASH 0; INVERSE 0
5190   PRINT O$;": ";FLASH 1; D$(y);FLASH 0:PRINT
5195   IF wincounter>=3 THEN GOSUB 7000:PRINT "----"
5200   REM --- Compare the categories and highlight the higher value ---
5210   PRINT BRIGHT 1;"Category : ";BRIGHT 0 ;
5220   PRINT "(";INVERSE 1;N$;INVERSE 0;" - "; INVERSE 1;O$;"";INVERSE 0;")"
5230   FOR k = 1 TO 4
5240     PRINT PAPER PAPERCAT; T$(k); ":";TAB 19;G(x, k);" - ";TAB 24;G(y, k)
5250     IF G(x, k) > G(y, k) THEN PRINT INK INKWIN;N$;" Wins Category "; k; INK INKRESET
5260     IF G(y, k) > G(x, k) THEN PRINT INK INKWIN;O$;" Wins Category "; k; INK INKRESET
5270   NEXT k
5280   PRINT FLASH 1;"PRESS ANY KEY";FLASH 0: PAUSE 0
5290   REM --- Update the total scores ---
5300   FOR k = 1 TO 4
5310     LET p(k) = p(k) + G(x, k)
5320     LET c(k) = c(k) + G(y, k)
5330   NEXT k

5340   REM --- Show totals and mark scores over MAXTOLERANCE in red ---
5350   CLS
5360   PRINT INVERSE 1;"Rival's Total Scores:";INVERSE 0
5370   FOR k = 1 TO 4 : INK 0
5380     PRINT INVERSE 1;INK PAPERCAT-2; T$(k); ": ";INVERSE 0;INK INKRESET;
5385     PRINT " : "; p(k); " - "; c(k)

5386     IF p(k) > c(k) THEN PRINT INK INKWIN;N$;" Wins Category "; k; INK INKRESET
5388     IF c(k) > p(k) THEN PRINT INK INKWIN;O$;" Wins Category "; k; INK INKRESET

5390     IF p(k) > MAXTOLERANCE THEN PRINT INK 2;N$;" Over ";MAXTOLERANCE;" in Category "; k : INK INKRESET
5400     IF c(k) > MAXTOLERANCE THEN PRINT INK 2;O$;" Over ";MAXTOLERANCE;" in Category "; k : INK INKRESET
5410   NEXT k

5420   REM Pause to continue to next round
5430   PRINT "Press any key for next round..."
5440   PAUSE 0
5445 IF (RND*6>3) THEN GO SUB 8000 : REM chance to play a mini game!
5450 NEXT n

5460 REM --- End of the game, determine the winner ---
5470 CLS
5480 LET w = 0 : LET z = 0 : REM Win counts for player (w) and spectrum (z)

5490 FOR k = 1 TO 4
5500   IF p(k) <= MAXTOLERANCE AND p(k) > c(k) THEN LET w = w + 1
5510   IF c(k) <= MAXTOLERANCE AND c(k) > p(k) THEN LET z = z + 1
5520 NEXT k

5530 REM --- Display final totals ---
5540 PRINT FLASH 1;"FINAL TOTALS";FLASH 0
5550   PRINT BRIGHT 1;"Category : ";BRIGHT 0 ;
5560   PRINT "(";INVERSE 1;N$;INVERSE 0;" - "; INVERSE 1;O$;"";INVERSE 0;")"
5570 FOR k = 1 TO 4
5580   PRINT PAPER PAPERCAT; T$(k); ":";TAB 19;p(k);" - ";TAB 24;c(k)
5590   IF p(k) > c(k) THEN PRINT INK INKWIN;N$;" Wins Category "; k; INK INKRESET
5600   IF c(k) > p(k) THEN PRINT INK INKWIN;O$;" Wins Category "; k; INK INKRESET
5610   IF p(k) > MAXTOLERANCE THEN PRINT INK 2;N$;" Over ";MAXTOLERANCE; INK INKRESET
5620   IF c(k) > MAXTOLERANCE THEN PRINT INK 2;O$;" Over ";MAXTOLERANCE; INK INKRESET
5630 NEXT k

5640 REM --- Determine winner ---
5645 PRINT "*******************************"
5650 IF w > z THEN PRINT FLASH 1;N$;" Wins!": LET wincounter=wincounter+1
5660 IF z > w THEN PRINT FLASH 1;O$;" Wins!"
5670 IF w = z THEN PRINT FLASH 1;"It's a Draw!"
5675 PRINT "*******************************"

5680 REM --- Ask to play again ---
5690 PRINT "Play again? (Y/N)"
5700 INPUT e$
5710 IF e$ = "Y" OR e$ = "y" THEN GOTO 10
5720 IF e$ = "N" OR e$ = "n" THEN STOP
5730 GOTO 5690





7000 REM Reactions after each drink (not implemented yet)
7010 GOTO 7100 + 10*INT(RND*10)
7100 PRINT "":RETURN
7110 PRINT "":RETURN
7120 PRINT "You grab a napkin and start     drawing plans for future world  domination!":RETURN
7130 PRINT "You take out your phone and attempt to take a selfie, but you keep getting the ceiling instead.":RETURN
7140 PRINT "You see some pretty girls in the bar. You try not to burp...You succeed but you fart instead...": RETURN
7150 PRINT "You see a beautiful girl in front of you! You wink and send a kiss... Then you remember there only you and your friend are in the tavern.":RETURN
7160 PRINT "You try to restrain yourself    from pissing your pants!"'" You succeed ...partially...": RETURN
7170 PRINT "You are not drink but you can   feel the earth rotation and it's movement arround the sun!": RETURN
7180 PRINT "You see that your friend brought his other two brothers. They all wear and look the same. You are polite and say hello to them!": RETURN
7190 PRINT "": RETURN
7200 PRINT "": RETURN

8000 REM minigames
8001 GO SUB 8600: GO SUB 8300: CLS
8002 GO SUB 8200 :GO SUB 8500 : REM Initialize stage
8003 REM PRINT AT 5, 3; INK tink; PAPER tpaper; "GET TO THE ";a$(I);" to regain some control!" : BORDER tborder

8004 REM ' Initialize positions for the letter 'O'/Obstacles
8005 DIM X(15): DIM Y(15) : REM Arrays to store 'O' positions
8006 FOR i = 1 TO 15
8007   LET xO = INT(RND * 26) + 1  : REM Random x position
8008   LET yO = INT(RND * 20) + 1  : REM Random y position
8009   PRINT AT yO, xO; CHR$ 158  : REM Print 'O'/CHR$ 158 at random position
8010   LET X(i) = xO  : REM Store x position of 'O'
8011   LET Y(i) = yO  : REM Store y position of 'O'
8012 NEXT i
8013 LET ywin = INT(RND * 20) + 1: LET xwin = INT(RND * 26) + 1 :
8014 PRINT AT ywin, xwin; CHR$ goaludg : REM "T" toilet 

8110 DIM k$(4)  :GO SUB 8260  :REM  Define an array of 4 strings
8113 LET x = INT(RND * 26) + 1  : REM Initial player position
8114 LET y = INT(RND * 20) + 1
8115 LET h$ = INKEY$
8116 LET xprev = x: LET yprev = y

8124 PRINT AT 21,1;"(Current keys R/L/U/D : ";k$; ")"        :REM  DEBUG Print the array contents

8131 IF h$ = k$(1) AND x < 26 THEN LET x = x + 1 : PRINT AT yprev, xprev; " " :GO SUB 8260 :REM IF h$ = "d" AND x < 26 THEN LET x = x + 1
8132 IF h$ = k$(2) AND x > 1  THEN LET x = x - 1 : PRINT AT yprev, xprev; " " :GO SUB 8260 :REM IF h$ = "a" AND x > 1  THEN LET x = x - 1
8133 IF h$ = k$(3) AND y > 1  THEN LET y = y - 1 : PRINT AT yprev, xprev; " " :GO SUB 8260 :REM IF h$ = "w" AND y > 1  THEN LET y = y - 1
8134 IF h$ = k$(4) AND y < 20 THEN LET y = y + 1 : PRINT AT yprev, xprev; " " :GO SUB 8260 :REM IF h$ = "s" AND y < 20 THEN LET y = y + 1 
8141 PRINT AT y, x; CHR$ 146:  REM Clear previous character
8142 PRINT AT 20, 1; x; ","; y

8143 REM ' Check for collision with 'O'
8144 FOR i = 1 TO 15
8145   IF x = X(i) AND y = Y(i) THEN PRINT "GAME OVER!": GO TO endofsubgame
8146 NEXT i

8147 IF x = xwin AND y = ywin THEN GO TO wonsubgame
8148 GO TO 8115

8200 REM SINGLE STAGE
8201 PRINT AT 0, 1; INK tink; PAPER tpaper; "GET TO THE ";a$(I);" to regain some control!" : BORDER tborder
8202 LET tink = 2: LET tpaper = 5: LET tborder = 6

8250 RETURN 

8260 REM Change Direction Keys
8261 FOR i = 1 TO 4  :REM  Loop through each element of the array
8262  LET k$(i) = CHR$ (INT(RND * 26) + 97) :REM  Generate a random lowercase ASCII character
8263 NEXT i  :         :REM   Move to the next element
8265 RETURN

8300 REM Character data
8301 RESTORE 8305:FOR c = 0 TO 7
8302 READ n1
8303 POKE USR ("c") + C, n1
8304 NEXT c
8305 DATA 56,40,56,18,254,16,40,40 :REM MAN DATA BIN 00111100
8306 REM DATA BIN 01111110
8307 REM DATA BIN 01100000
8308 REM DATA BIN 01100000
8309 REM DATA BIN 01100000
8310 REM DATA BIN 01100000
8311 REM DATA BIN 01111110
8312 REM DATA BIN 00111100
8321 FOR c = 0 TO 7
8322 READ n1
8323 POKE USR ("t") + C, n1 : REM CHR$ 163 T
8324 NEXT c
8325 DATA 7,7,7,7,255,124,56,56 : REM Toilet
8331 FOR c = 0 TO 7
8332 READ n1
8333 POKE USR ("o") + C, n1 : REM CHR$ 158 T
8334 NEXT c
8335 DATA 97,102,102,255,66,66,66,66 : REM CHR$ 158 'O' Table 
8341 FOR c = 0 TO 7
8342 READ n1
8343 POKE USR ("m") + C, n1 : REM CHR$ 156 Coffee mug
8344 NEXT c
8345 DATA 0,0,0,124,188,124,60,60 : REM CHR$ 156 'm' Coffee mug
8351 FOR c = 0 TO 7
8352 READ n1
8353 POKE USR ("g") + C, n1 : REM CHR$ 150 Girl
8354 NEXT c
8355 DATA 56,120,16,57,254,60,126,36 : REM CHR$ 150 'm' Girl
8390 RETURN 


8400 REM SubGame won
8401 PRINT "YOU WON!!!!"
8410 REM *** REDUCE ALL CATEGORIES by 4
8420 REM LET =-pointreduction;
8430   FOR i = 1 TO 4
8440     LET p(i) = p(i)-pointreduction
8450   NEXT i
8490 GO TO endofsubgame 

8500 REM INTRO
8501 CLS: PAPER 5: INK 1: BORDER 0:
8502 PRINT "Welcome to "' INK 0; FLASH 1; "GET TO THE ";a$(I);" to regain some control!"; INK 2; FLASH 0; ""
8503 PRINT "Subgame"'" By Firelord Quality Games (c)"
8504 PRINT : PRINT "Instructions:": PRINT "In this game you must get to the goal!"
8505 PRINT FLASH 1; "To reduce your drunk stats!"; FLASH 0:PRINT : PRINT "Keys (Ri/Le/Up/Do): W, A, S, D": PRINT :
8506 PRINT "PRESS ANY KEY": PAUSE 0
8508 CLS : PRINT INK 0; FLASH 1; "GET TO THE ";a$(I);" to regain some control!"; INK 2; FLASH 0; ""
8557 RETURN 

8600 REM INIT VARIABLES
8601 RANDOMIZE: CLS
8603 LET tink = 2: LET tpaper = 5: LET tborder = 6
8604 LET curlev = 1: LET wonsubgame = 8400 :LET endofsubgame=8700 : REM Adjust to single win
8606 LET pointreduction=5
8640 DIM a$(3,6):DIM b(3)
8650 LET a$(1)="Toilet":LET a$(2)="GIRL":LET a$(3)="Coffee"
8655 LET b(1)=163:LET b(2)=150:LET b(3)=156
8660 LET I=INT(RND*3)+1
8665 REM LET t$ = "GET TO THE ";a$(I);" to regain control!"
8670 LET goaludg=b(I)
8690 RETURN 

8700 REM End -return to main game
8750 RETURN :REM RETURN To GOSUB of the MAIN GAME



9000 REM --- Set up the game variables ---
9010 DIM p(4)  : REM Player total scores in categories
9020 DIM c(4)  : REM spectrum total scores in categories
9030 LET r = 6 : REM Maximum number of rounds
9040 LET n = 0 : REM Current round
9050 REM COLOR VARIABLES
9060 LET PAPERCAT=5 : REM CATEGORY BG
9070 LET INKWIN=6 : REM win stat color
9080 LET INKRESET=0 : REM initial INK
9090 LET MAXTOLERANCE=r*10-14

9100 REM --- Initialize the Drink List (D$) and Grades (G) ---
9110 DIM D$(16, 18)  : REM Drink names and countries
9120 DIM T$(4,18) : REM Drink Categories
9130 DIM G(16, 4)   : REM Drink grades for 4 categories
9140 REM Define the drinks and countries
9150 LET D$(1) = "Ouzo - Greece"
9160 LET D$(2) = "Tsipouro - Greece"
9170 LET D$(3) = "Rakomelo - Greece"
9180 LET D$(4) = "Tsikoudia - Greece"
9190 LET D$(5) = "Retsina - Greece"
9200 LET D$(6) = "Whiskey - Scotland"
9210 LET D$(7) = "Tequila - Mexico"
9220 LET D$(8) = "Vodka - Russia"
9230 LET D$(9) = "Sake - Japan"
9240 LET D$(10) = "Rum - Cuba"
9250 LET D$(11) = "Grappa - Italy"
9260 LET D$(12) = "Baijiu - China"
9270 LET D$(13) = "Gin - England"
9280 LET D$(14) = "Pisco - Peru"
9290 LET D$(15) = "Palinka - Hungary"
9300 LET D$(16) = "Beer"  

9310 REM Define categories
9320 LET T$(1) = "Stomach Endurance"
9330 LET T$(2) = "Brain Function"
9340 LET T$(3) = "Body Control"
9350 LET T$(4) = "Hangover Severity"
9360 REM LET N$="Player" : REM player name

9370 REM Define grades for each category: (Stomach Endurance, Brain Function, Body Control, Hangover Severity)
9380 RESTORE 9420:FOR i = 1 TO 16
9390   READ a, b, c, d
9400   LET G(i, 1) = a : LET G(i, 2) = b : LET G(i, 3) = c : LET G(i, 4) = d
9410 NEXT i

9420 DATA 5, 6, 7, 6, 4, 7, 8, 7, 6, 5, 6, 5, 4, 7, 8, 6
9430 DATA 6, 5, 5, 6, 6, 8, 9, 8, 4, 7, 7, 9, 5, 8, 9, 8
9440 DATA 7, 4, 4, 4, 6, 6, 7, 7, 5, 7, 8, 8, 3, 9, 9, 10
9450 DATA 6, 6, 7, 7, 5, 6, 7, 8, 4, 7, 8, 8, 1, 1, 1, 1

9470 IF wincounter=2 THEN GOSUB 9600 : REM Option to Unlock RetroWars to BoozeWars

9500 RETURN

9600 CLS:REM Option to update the older RetroWars game to BoozeWars
9610 PRINT "Congratulations!! You won BoozeBattle 2024 two times and have UNLOCKED ";';FLASH 1;INVERSE 1;PAPER 6;INK 2;"Buy Booze and Sell it for more money in another place simulator! 2024!";FLASH 0;INVERSE 0;PAPER 7;INK 0
9620 PRINT "------------------------------"
9630 PRINT "The SECRET code is :";FLASH 1;"BARMBOOZUP";FLASH 0
9640 PRINT ""
9650 PRINT "You will need the original 2022 TAPE of Buy a Retro Machine and Sell it for More Money in Another Place Simulator!"
9660 PRINT ""
9670 PRINT FLASH 1;PAPER 6;INK 2;"  By Firelord Quality Games"; FLASH 0;PAPER 7;INK 0
9680 INPUT  "Do you want to play the UPDATED game? (Y/N)"; q$
9690 IF q$ = "Y" OR q$ = "y" THEN INPUT "Start the tape and follow the instructions" : LOAD "BARMLOADER"
9691 REM PRINT "Press any key to start..." : PAUSE 0 : CLS

9700 RETURN
// The two owned return states. Other celebration states remain untouched.
REPLACE ~csrcele~
IF ~Global("CSR_KORL_RET","GLOBAL",1)~ THEN BEGIN 1
  SAY @18012
  IF ~~ THEN REPLY @18013 GOTO 2
  IF ~~ THEN REPLY @18014 GOTO 2
END

IF ~~ THEN BEGIN 2
  SAY @18015
  IF ~~ THEN DO ~SetGlobal("CSR_KORL_RET","GLOBAL",2)
ApplySpellRES("csrxp175",Player1)
ApplySpellRES("csrxp175",Player2)
ApplySpellRES("csrxp175",Player3)
ApplySpellRES("csrxp175",Player4)
ApplySpellRES("csrxp175",Player5)
ApplySpellRES("csrxp175",Player6)
DisplayStringNoName(Player1,@18037)
DestroySelf()~ EXIT
END
END

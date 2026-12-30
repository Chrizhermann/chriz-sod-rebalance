BEGIN ~csr285pt~

IF ~True()~ THEN BEGIN CONFIRM
  SAY @28506
  IF ~~ THEN REPLY @28507 DO ~SetGlobal("CSR285_PORTAL_ASK","BD4600",2)
StartCutSceneMode()
StartCutSceneEx("csr285go",FALSE)
DestroySelf()~ EXIT
  IF ~~ THEN REPLY @28508 DO ~SetGlobal("CSR285_PORTAL_ASK","BD4600",0)
DestroySelf()~ EXIT
END

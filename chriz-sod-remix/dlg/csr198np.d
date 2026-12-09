BEGIN ~%csr198_dialogue%~

IF ~!InParty(Myself) Global("CSR198_BOOT","LOCALS",1)~ THEN BEGIN boot
  SAY @5
  IF ~~ THEN REPLY @6 DO ~SetGlobal("CSR198_BOOT","LOCALS",0)~ GOTO join
  IF ~OR(4)
    Global("bd_npc_camp_chapter","GLOBAL",0)
    Global("bd_npc_camp_chapter","GLOBAL",2)
    Global("bd_npc_camp_chapter","GLOBAL",3)
    Global("bd_npc_camp_chapter","GLOBAL",4)
  !TriggerOverride("ff_camp",IsOverMe(Myself))~ THEN REPLY @7 DO ~SetGlobal("CSR198_BOOT","LOCALS",0) SetGlobal("CSR198_GO_CAMP","LOCALS",1)~ EXIT
  IF ~~ THEN REPLY @8 DO ~SetGlobal("CSR198_BOOT","LOCALS",0)~ EXIT
END

IF ~!InParty(Myself) Global("CSR198_JOINED","LOCALS",0)~ THEN BEGIN first
  SAY @%csr198_greeting%
  IF ~~ THEN REPLY @1 GOTO join
  IF ~~ THEN REPLY @2 EXIT
END

IF ~!InParty(Myself)~ THEN BEGIN again
  SAY @%csr198_rejoin%
  IF ~~ THEN REPLY @1 GOTO join
  IF ~OR(4)
    Global("bd_npc_camp_chapter","GLOBAL",0)
    Global("bd_npc_camp_chapter","GLOBAL",2)
    Global("bd_npc_camp_chapter","GLOBAL",3)
    Global("bd_npc_camp_chapter","GLOBAL",4)
  !TriggerOverride("ff_camp",IsOverMe(Myself))~ THEN REPLY @7 DO ~SetGlobal("CSR198_GO_CAMP","LOCALS",1)~ EXIT
  IF ~~ THEN REPLY @2 EXIT
END

IF ~InParty(Myself)~ THEN BEGIN in_party
  SAY @3
  IF ~~ THEN EXIT
END

IF ~~ THEN BEGIN join
  SAY @4
  %csr198_release_transition%
  IF ~%csr198_join_guard%~ THEN DO ~%csr198_join_actions%~ EXIT
END

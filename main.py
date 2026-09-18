# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Rayk Kretzschmar
#
# The MIT grant covers the code in this file -- the market/SELL layer and the scheduler.
# It does NOT cover the base85 `_TRACE` field plan below. That is no longer the reference
# dataset's shared meta line: it is one team's action stream from a public competition
# replay, and the provenance block above the blob records which. See NOTICE, and the
# "Provenance and licensing" section of README.md.
"""Kaggriculture submission -- a harvested ladder route on closer_cleo's machinery.

closer_cleo tier 9 with two changes: `_front_run` repaired (the original left it
unreachable), and the field plan replaced. The tape this file shipped with was
the reference dataset's shared meta line; it is now the 719-action route a real
ladder opponent played, taken from the public replay named in the provenance
block below. The clone detection, the terminal handling and the market layer are
the reference agent's, untouched.

The route is why this file wins. Against the agent it replaces, in live paired
self-play over 40 fresh seeds both seats, this one is worth **+172,324 paired
margin [+161,961, +182,688]** at 80-0, banking 142,192 against 56,030. It was
chosen by screening 99 distinct routes harvested from band 56159091 -- our
strongest opposition to date -- on that same live harness rather than on a panel
of frozen recordings, then a round-robin among the top ten, which it won
undefeated (+2,704 to +10,298 against the other nine).

**It does not out-produce the route it replaces; it out-trades it.** The two
plans issue identical unit actions where production is concerned -- HARVEST
476/476, CARE 417/417, FEED 367/367, COLLECT_FERTILIZER 367/367, PLANT:WHEAT
163/163 -- and realized sell volume matches for six of nine products. The whole
margin is won in the shared market: against this plan the old one's shed pins at
the 100-unit cap through the midgame and it cannot sell what it grew. Two
candidates together bank a *smaller* combined pie (~160k) than two copies of the
old plan (~192k), so this is share-taking, not growth. That is what the meta
decode in README.md predicted -- the opening has converged and the edge lives in
continuation and market execution.

**`_front_run`'s gate now opens, and it still buys nothing.** It reads `_TRACE` to
predict a glut and gates on clone confidence, which is action-distance against
`_TRACE`. On the outgoing route that gate opened 0 times in 4,302 panel calls.
Counted over full episodes on this one:

    opponent                       calls   gate opened   orders appended
    outgoing route                   717            24                 0
    107937266_1 (screened rival)     717           693                44
    107957794_1 (screened rival)     717           693                44
    108017279_0 (screened rival)     717           456                14

It opens against opponents that are *not* running our plan, because the builds have
converged -- these routes issue identical production actions and agree on 66-87% of
all actions. But opening the gate is not the same as having a valid prediction: the
trace it then consults is *ours*, so it forecasts our own future sells, not theirs.
Paired against three independent routes, turning `_front_run` off is worth
+38 [-121, +197] -- zero, with the sign varying by opponent. Sweeping it against
`route_variant.py` says -3,480, and that is a mirror artifact; see README.md, "What
`_front_run` is actually worth". `_FRONT_RUN_HORIZON` stays at 1.

`_terminal_action` still takes over at step 717, which is deliberate: it
liquidates from the observation, where the route's own rows 717-718 assume the
farm its episode had.

`_SUPPLY` and `_RACE_WEIGHT` are calibrated to *this* route and do not transfer.
Regenerate the first with `tools/measure_supply.py` and re-sweep the second
whenever the field plan changes.

The `_front_run` repair is worth +656 paired margin [+496, +815] over 200
both-seat seeds, but that was measured against `closer_cleo` itself, which is
not an opponent this ladder runs.

The route this file previously carried -- Sufi Afifi's seat-0 stream from episode
107046935 -- reached 2002.7 on the ladder. Its own measurements are kept in
README.md under "What has been tested"; it is the baseline every number above is
stated against.

Original header follows; its FIELD PLAN section describes the tape this file no
longer carries.

Closer Cleo -- tier 9 of the Kaggriculture reference ladder.

Meta field plan, sells reordered in place so buys stay funded.

STRATEGY
Same meta field plan, but the SELL layer only reorders within the market slots the plan already used for selling. Nothing is moved into a slot that was holding a purchase.

WHAT THIS TIER TEACHES
The subtlest lesson in the dataset, and the most expensive one to learn the hard way. Sells fund the buys that follow them in the same queue; hoist the sells out of their original slots and a BUY_PRODUCT WHEAT later in the turn fails on a near-zero balance, animals go unfed, and the farm quietly loses far more than the reordering gained.

FIELD PLAN -- READ THIS BEFORE REUSING
This agent does not use an original field plan. It executes the shared public
meta line: `scripts/cross_team_identity.py` over 530 downloaded replays finds
identical 712-turn farmer/hand sequences played by large groups of unrelated
teams -- one group of 29, another of 15, another of 8, with 104 distinct teams
appearing in at least one shared plan. No single team is credited because the
line demonstrably belongs to none of them.

What is the author's own, and what separates tiers 6-9 from each other, is the
market layer: which product takes the earliest slot in the order queue, when to
hold, and when to liquidate. Their head-to-head ordering differs from their
standalone bank ordering, which is the whole point.

Measured end-of-season bank: about 148,546 coins against the built-in
`starter` baseline over a 720-turn season.

This file is self-contained. Rename it to `main.py` and it is a valid
competition submission; or import it and call `agent(obs)` directly.

Part of the Kaggriculture Reference Agents dataset:
https://www.kaggle.com/datasets/raykkretzschmar/kaggriculture-reference-agents
"""

import base64
import copy
import json
import zlib

# One route serves both seats. A seat-0 recording was baked alongside this one and
# measured on band 56063196: identical banks in all 87 games, with the resolver verified
# firing 719/719 turns on a seat-0 game, so the split bought nothing. Its source episode
# also finished 169771/0 -- the opponent had died -- which is the free-win contamination
# harvest_episodes.py drops on purpose. Re-add a per-seat route only with a panel that
# separates it from this one.
# --- route provenance ---
# Field plan below is the action stream team アルモンド played from seat 0 of Kaggle episode
# 110000384, downloaded with `kaggle competitions replay` under rules 2.11 (episode
# replays are public and downloadable) and 2.6.a (public data equally available
# to all participants). Episode seed 942825578; recorded banks アルモンド 128711 / Mohammad Yaser Hussain 70306.
# Behavioural provenance only: this is a record of legal public play, not the
# other team's source code.
# --- end route provenance ---
_TRACE = json.loads(zlib.decompress(base64.b85decode(
    'c-rk<O>Z1oa{Mnm_d)%^Cg~ej>YWi*GaN{i8|wiv7{F^7FxH2$Z^r(2Q(|{l)yv3;$XCVDuHlm!t!CBxewmSxkw5>>)xZ7v+h70k+tok)eD%})r%zW;tE+$i^*{ghzn;H%{`l8lfBTQW{P*+cpRfM#`Om-n^zq@{=eLhntE=Pphx_M$_ivt7KVN-1eE2YYcYXcz^taXc!9PBHeEdFt^7rpQ9<IJT$NBK38TUWF|Ka}28{a-0uU4Dz^{4L-ho8RuN7If^51*&)c<%H2w}1Nl)9F!P9&{Rnq0!?{(_fE!(Y)#M!<VK^UO9Rkd)FU6zyI*=m*<~6e*V&R=VdPwFnL+?6xqQK_iqnI|H6zme~RC8JbZfm`r+-p=+fzz?x<ZJ+>U!(!k-R@chCR-!{Nijk6?+k<HcL>+~*%3FHcLpX=X<?Y27yIJg{IXfw!HTcD#Q)d~82`9VRmDfBe#t$s2}09-e$2Y-_DrU3^&&llNX`G#~5XH`5U+PkLN!*1*Oey^LSa3{M_pj{op~aX(GodpelId(RITz3+TPf`LDuF5?!21?9arjCY*wILz())i7@h!_4M84tMkGCB_}hGaL7pUzcCp-tez8@EiSFGTwTlv8yn45DYB1Kwfb`$%LL7pk7-T(Baw6fPyP&)_}IJDm|DyuKCbq3wbuDwsXMs2c}WqFl|HOR~<L@(5%z{8BdA#@8xe#|K&X7;lqc++s9x2c=-7E{=@r!X^*(eli&|41~0JVlV_eSgXU|v?@nIK=%>&7eU&&q;c_|Lw=+CkrLCcAI990@n2j#)Y4U2&W#_Cp@5bm{r01y7!Tdd8B>T>l;W4k%Ot61vwfAz;ysWK-TRWT%bI$5y-_2O(<X!jqD(kpiX3fpQH(i|J|8GkDwqNbi`#w9|CFCUUTZ*UXH5RX4=4i8vD>D|=z0BSxFMR|AvFFKkK?b;SJ7*6sLP%u$?9n_K1f|ggX5zfoTFaHV^D{?tuE|InD?5+iUeMh01HZrj_|JWK1{vkcD(G>(tl_>idxjfp&%+2Fa-3OdBhOsk!04Ua0l6`i&o{U!b~x~G@eUM7FpV+rqpf3^&@&j|hjLii0|5$tS`@}SkpYP9l!ge|9={VJQ7}!m3xvN4K@#gzEfSDgBjQGG4U`J{Uwv2cTwCfr2quabO!lE~8o-fJxq0K5#|95$F}Y;=E=e^P!8=!2G`j1iD{cE!nWxxCe9xBA+Ia1aBUiXvZB*903RnPd_(X=f@3;*HelwilhFI1vL4C89Ou=O23shf%-m@WU*kuT9{a3Mr16oAe%p#g^SR%ivr~kqpZ^0yZrzg09zcDVa>#!i06*fFK<*&%++jDasTo8yPZ|k`Bfz@WbsK<=UxGH6{?s}G4=d3Ok;aLiDqIS?Ln^|4f)n)fuD29Z{;uz<_n?CER38O6wljJsQALs<0*Wwr@8w7wL9d=dua=DB-Fh#gkwXi`OEs-p2(qo{YYn(>R+)xa0J}xs#V`{y}1ONlbDghl?ExUduGl`<CbSXK9eB6V{3IY7A8No~fT!I%FIFA#2WzTaPUPs{zy&y1UeB6xDC+~Up@!_YcWddA)>wY+k1EKTc<h`$#+s3xQoQH$yX^g*(iYE_md=hr#2D5J(#&l-{5S%XO$H6WoXU{^Y;jHN0<&WbK&9_rC(vx+&kwHfA$ZVtUaumgp=tB5wp0Q@M4xQ%9DcSy``}@=5$NS?S4j(`M8LVyO9H{rr>lgqiL=3J#6^n@HsP~>ZA6tC6O>)e*e)f9N)xq@VHvV{yD`tw@BllHS$Q4ZdA~;J<)EzH^KFfun+nu0gwnF_g?zAvx2Dl+U*+H{Q`ZJHi*A>?m33HIPxhf{oRbz|LQefA6N@uplbeMG*H<9e=rhS)7(%@Z}HrVCCDNeM4mH;{xYWr}!FH&o0)k#>7J2Tn`pzHDfR6hsf_2J?9pS@v)pW*1!AK(UzlB2LW(0cczQJZm+>(_5`M`#oO2Qtc^&zg5Jq4m3mhffD9gg8t`(miDaT^<l)2`{baqR01oRHs+sNDwe52uq~M<aaE}7oz*yhm#ovnixHIka-I{^v$w&*?=1)KvhnMa&sa!F6#;9D1B|yFxNS)Z~Rpp$?<%Y?qzUfIn<9;XuN^<Y@30ic4urVxHDSHzG1wGjMQSAz>cJW4Vj=S2krR}KR!H?oY_f#Y2v#&G0{S34#~c8WIiOfIRzQ!G&r^7sdxydX*{VJj+$2*p=^>@_TTibT)N$ni`QlT<5>msmXo(u@-e1U$Wl0|PwO*<S_Ja0dm_Ds;Vl?{QGjy|(PYSJP&}Rd1wvz|;P=JFK~vGyF_3$?1qQ`t`J9~&?>6%+S2u|Q%-Gx)`8h<prV?|_WN4uK$ILoSR`4%K6eA@=RKm|A!aX{U4*W8={Z9=wVoQ3+W)23B`U~c8(p20yQxatF^$w%qn>+Br+wF^gyG?;km=!IfLrnu3m&Fw?ko?++V<wIQHYP*-u3@qb4q!?Qv^{3yst~&n><uH|)W6b!t1g(d=XT`dB=2^5Wuli-=_++!&l(K6bzTl;l%SU8u@?~dO-b~ITjlM+dY-Dj#0+qsvJlU()%+->qZ0#Om8Og;r(m&0<!NYXkjG2SoVAP#PIAs3?{ww3uY|sfyg$<x2N*v?KEc2<O$W<?N)^f+;V1&(@e8>ik#_NPOm<diWiAwBN=$)stfpo~)=|Mcel=HVR@xx|ErsvI!*;V-G81=|-D}`KFS{v6jXPN$9DN?Q84PF~u~I88mJfRM5GFlcwLiT7@TXIdP19;};{D5G)|)g6vp2(LQsXrSE@Mm*pw~gLHT5=zKStQP6~Cd}KV?cQ7(0gZhAy=m)dJ*=`#J6%PH<<anvC7n%sm$H1Y4ouD=iUV+-i&`I+X0<Zv|mF3SUS~VJ2zxt+j)zheA^DeJWpUDcJ9G!eIoU!e_T9S=_%9X)cJ*(xN8HZ1^lsSWqL>f_+`<E3Ed&tY>K_9&^`3@BAz-FcE3y0Ro-6qHx8<AFXac)LUf?#LIub%*P^dLaw;lto_0+@d;~`Dap2&@t?CLnLzd%(W%nOyc^SRbP1_Aww2y;tf_trh@yCOT&-d1p|_$>gBjkRDwAgFym?wOBDY!0%^X4nXLRD$AcAX>X`1E2rZ%YeltLcJQ!%LKMng7?V%tU|JwejB=B%An1FXvEV#jkS+H6Jf2bc$}+$^P5%w4H@BT6jI=$|MzFoJ_co6czs@HMd|d@;Y8-S@iwRU!{VgNZ(Y*2DoS2LSL)r?lrC7ue*>^5qe?1}lPTLb-5Ob-A&~E8z2sV7sS|RbF!LA#aUo43ie(^F0Y+l<JsjKB!pA3<SwD04t51y~5N5P?m$51F%K2F+xUw95Z|+FHz=C(dB|j$>b2~>TFyTl4vk=-OfNMvmaR0Q8IIKC*O$LImuESPhcTtf_?Uc<!GStkcTyCVosLoPL^@LK%wG7YqZEUvw!LklHlu9l&$GWU*?`?1+p*>x7(-LnT_iu9n2~llzd<ts8aAF$m)rjhnEzw=r3;yJu6DZQm6E~L#-aF35NA^{X6vtXeju|A0x)O4T$ee&{Q<^Gc=xXnk`F8;Ma;wyChkw{pqiGtZ-B&`wUDQzxENy&m0bTn1YY^imlmZxTQU+6O^=SW<ren#KK|AH4LYxL`XtZggPPCd&Dot6o%0s;Jvlu9ER(xq|@-^BttATm<|y71NsmkRc^A?&jtT>3D5i5KiEk{*>R)6F6BM<PJ8a-vA(Z26@movWl^gscbTQzx8u{dl&`I8!sAn+%x<ccAb{COQ9AcV_H{x=a>D64l#rZzO~Sb8l|n+2pKyF_W@d9~ji%{*o#ympK%<i`F)x*zEM6hL&Sq8cH$Y8IBG(=lC{L}QvGGW5^HJyKIWv(SEJhe+;QE2Hd^i9vO>Pz(MV$cTqI$rbke8<3bt@Xgsg4>4te!8-ss!0?v|?tILFnvFlj#7Xa!Dd+6u1q5TsB0!fWvCBGQ6>O*378<!sf#Q)8LfyrJ7;k|3FYv;j&&LgkQ4Ppx{&dtKu69b1g|p-1f2+4&QzEB~7@Hd4#|}7HueT4@zB-N<@q#wy6=DL8vBt!*tz?dSb!cTP>l}5@XBI1Fi^_ZS&j+nfH_vK}wV{5b3K3ML7p%L${o%pHn7Rf=<MeAS&nzwkucv?PpgGlAZCejWV@kpNOv*-rmWM*)OwWOeH~{5u0e}G3NSwL8MJVoS}e#QXY;BEO#p@6=hF>*M|IesD5A`THaM>HQ!b8FXXk-%GN@UMQZkT&6#Hl1BbVeMZshj5RwCiLsAWxOU{dw#gk7myxTLoV-_-KL5cie6*;~+ShAWr<xBgi5I~QYUE#DNlxj}M>dt|o2@)3V!QA>?Sr(}uC>9f7O!S^$tf*q{(JKRIsRczcUwOc>OQK&Gt9gk$xxRGzlDQ(zQ-DquR$~Yp(rHP_o?4qm7fh*?VvR~V2NhYmluu<=S&B{tRfEp^W-zS4DqvF{|1bL34F77+fsw+TE}&Cp9Tm>3@)?laBsU8%lWx8NH3<?x7%N0GchC=wltPR_-KKrvVJD_wPE~th?Tm9br!A}5q|w;KbP=j~0jU*rMuZ|GgGiSD%bYlDM0+mj2o-<B%VnT)NZz@R6CJ2b0LaA;Yc&2>itScQ9DsNQO#zEpY^*|fSCwLW@hJluq+BDW`sr`#V<*=gJ7h@Xw4<U;xv828JpqA(#1cY@6_AW&E6dW4EW|b&v_GDkgRG=_2~&H`+O;|Pxip$7XZa$hNHi1x0$}kH2`r8H8vJ39KpsyZ(A1tW3(HgwqP-q7j;HiDq{h+H?6nEJV)aWU&Yq62<HXIVO`25Rbpr3q7U_0AWBQ=u12I6Uy7O7W6T?MfivjtyqEE(f86Ot$utAYF*m~)jsp6)}_&X>QrnM(Fwh|oAvar2M!BICM<84@^5sTbGj}xHnHs96WzoN{9p&A6j_;mXLmkNgc^_`qcXlH&lW1g_=B^1=j8ow)(4pfRFm9(J4ZvX~0e}_`8MP3KI`FbK^fCXr&#Hlk}GQWs`A}0TV5wSH2?cCgivkf+tz9xLtatiRXMP?Z&6ox=neso_iG?8fd7AR5mc3P|y7Sy5Kh?2k@+<odjcFd2-yy#n_&MQTl3x}nYTog@01WZ}<B`cj>-V`1=02LUnueRQe>j`z6Bj=JcI#m}r{hy|y`staVPCE&b*|DJJAgSvjRMesUqFC8yde)TCD~9Qzf(>~YD3-gzBvU$(0Wr0Q;tJ4kHKXLQ6k8sv;Ugp5Rkj)Gp8%GoN2Rpx9f<=P?P^xm?5u*NW5tGxx~UkJNp-J<z0<F01%?75IJncy-i-(p!QaCiZs?QVFkdwf8DlAnQWzO7Xf`sm<YO!jG;Z!rlBUNqxZ$y&t-Q8Xg#d8OiFiND490F2kx_<v6_&O#Nc1yWCWn_4waE=>uoZ$|QvemDq0Kl!QIZG%i7};%BCEKzx>-JJ&}_8Qc2DvAIN@Ej=tzII-C`yzl?VVYBFv)K12fPeloH)3(3%CI2xhZ5RI)-U1Ik`;@b!*8rB)u@hK6M?<l1`7W)_#^YBxH5+!>xilPFEEz*VQnt?y}i+OB|+;&Bd&=!H?ClV9nhNpW_OU;lJ=;UvHCw<kF;n+`4QzLc_#k4hHq@Yf@$R)<i(bmrOe%zm01<(X?rkzA2?=5oKxjF2Vr2v{71at67$RR>^$cMDCK*ZO56%hNf!$IB$E0h%7gxU{SfAu+kAZ_Ex)Lk*mClsUGE?Fo$FDwBNd*X({jMmb@SW*k(?oK#9H%{WqMU^h#>6Wvxk`#z{rdJ$ktxJW2oCOV*<LR_3Q%!ITZd4j~+N`|py&Jm6^S*VoG&_p2milarSAOZsvI7MfzZctx+G$1IS;RS|)S7<NMa+GIx4IY4sNib6*I@ru+T5rs#I74C!8lx=rm&hvhI{G#ZCzo-XnxmDPDtUpm(w?NI9eA0YpJ0_MmMeZbKA@25yd0g9_wT5D6!2*pcF%kp%mF^~{ZSw+Zz=_fNy;XwwHGIk;bPN%OKWHwG%5E_-CjEIaA{&1rz!Y^Q{Yk(6jNRTHrUW?>MHXP92jPOW4v}sIYaU$@g<4gz5fm@Jxfo^A3=-WVdRfHnuZR8V1~hj;81DyPyjB$@0ZNC;N1EH>=B@il3a&EIU!Jkj}-dgm<!7uXp;@P6DhNq1`dLZbY&$t3_M{h3Ub?j&byzyLLMC@J?;#X5)QyAUi;c9^IU{*2EE+*)8<Pl?hKjp4MeieQULBah_Kf5l1+({%<d58lEX0?P9+DtK$M$;KgN%8117@O3;|D?+QohDja$Kqm9DUH``K88&@cuUQlVNFSJ{+phc^U>wX%?4N(5N}rzt}NWJ^V*6Kyq>3!Ex~QG>|Y3gAgS3(P(Ab-nEz|2VyM;#2hQsr22^1btvOyfMvA3U_x-2MdUT`4PMofv|+rw~|r~8n41`7(XFvMJ&@E&JU|9#*AZ&BtVo%mLmo65HVif_JIY~pZ2GCP|hw*EoPen`!N~oQtV)4^6!MpoflUh8*E02K@z`ZIYk-Wfc?!>#%C`&7Dl5XCwd1L=x_y7a@kZSL%x&C5<5|p=wm`}^a-`DOhY4q+dKv^r?Xp0NoJS^+DUtvxsEa>o#M~aw|Ml5yoIEUG5}u@h!Sm3ueM@n%S^Qlo)<_%0lr~c!~P#1ez<>pu(lRH<XNhXOJ&dGL~{6Jts#F_m*updPn}Qd-Vy$eg2Vvvqocy?k}RFYvVv@UYp3v7#c%n05QJoK45w@Cyv(3$ryMdV3K%fKi7~M2)9ql_jH8CRktQCEpB0rduM3mRbY<faV907*CqM?^G&MCWyHwa%c5xE&BeHmDV&_7Ffh?8Wsm@UHe+}K@n-WY5?&BVwfgcVnsD{E>h+eppZJmX?tfJ1nnqpw!A!5Litt}J8C4|>hWIM8S;xPlkD+9KTE|oN1*Ke@(x~*vovwB;=hYbXtsz9W}obFD?f#+sr+tN@1a+v(+J3eID(Mf|CAY{O9lpeB{v2H6FJZ3>Rd`izyzNIy~-GGuY77QR+LPiA~*$f`wdJgc!$}o{7TF)#LKHmv}D=lH30z(Dj$+o|85W_ZTW<4W(R1#`Ml#JJ0pz;<S1wnew9gT3&(j(F4M<;-wAuom<5zHm3X)>6fNUk%)a~5EPCg6+RQ7(Xl&q+dtMAW$)Kbo{})4zA)j07$05xzu9bV_CIDFdm7Ayw&1!zY`=HH2&OhPFvr1+LLIg^A*h1gJ-hG=Ve3O$YL;nvy8|gue79z(Sijgr`#h;Oi$pWrfE2of;6S5YM)o=EP=}T1dnjrm_|*xpua-tB>Yt0Rx%=?@^_tz+@G<Fp%}@%l3hh*J(i-L7ByUpnjgIfC(<;ZsHXWL#Mc3QGk!-CMRKc|BNsR&OXuz%u|lr)Xd}<&+17iQstT8S2K(>DgMA<N#XTE{*_;&vd-oQRu;8r)bZRYb6kl0-&7=QXaL2h?|B&TOx+`rdc$$DB$OI$doTvV6|2Ze9xQ~zFNXjj6NN{p!B2N}pFAsrKUm!JV(&8>!&J?tUV*jc&Ez%$$QM$njA|gBl&fhvMu$1cU-h>^f|EcD)CIexG95s!Eh;E<+BYd%s++Q#$HPQ@#DD>$LGc1c*C{VwRj)3(0U5rNX3kX-xyBp^UlXiXV44!bBIMQ{i)OfuYeuRw8y254V`3<e#db<ET&q7b*tg2mw*_)jMV1JxzV$UA(+F?on<7=R){eo-f#?d44aI5>8PEz9i@;>;2<WulKz*n11tg^1)-oKU32LYtS*mzY=M~-qZe6071Q;+$Ce@0>QPEN`g|Q8_XL)tS(YMt{p#737759i438UYP7&E@;a_NLjZ9&|h(1)ZIXZpolZAt;tWGE>9WI%=K0XrGLfQs&4!!<fVJ>RXZR`pf?0yQ3cCcY%_0Yt~z98Wi>npLlAW?R6}jX{MvN-f0HIbK4GGh@V{L=6h%;CXXLI^#B!Yi&V)G3?Gvyr?zB=jeeXi6>G4gq@p}D$OK)wj$AbFlyG3-B(Ko*3dYE^a%`8u;fXUqq|5nQkWvXzo-+TC#S|~8AEiz=ibzWo>=`uk33BUS48a3D_VsI8o`URsk<V}R$T_l;`C{dmAjbOz)sy|mKnS>35XOX${3y|Gez-H%H*G0jH_)j>*4}BqnSzK7-{wR6)$Vtj?R)Y&?O-wrYW^RJtz-7S-(1ZLaWz8e|FC^zgU%Gs-wJdzjR|OFKEkcT_4)aI@_m!OHT8Ws&cHh1)rG2|4tE$ox>oqDoOhi+%jeanfr!#1r=qZtOBmQv@6Mq94W&9l7J9*K-0RZ#)ve$5`Q33HWZOMO43%43B^uC1T3o!53Yr*Izle9yH$b45~Shl2f6AyN0PwdC~#L;-euoO_Htfi(y`}7B%gfhlUdDHl@7!)Hi|$sO3<yyZXh1?kqb=$b+aX^aiwsO4TAg15fUSK1&mbJ>46b=mKy^FwW`HS<|=)#22v&gFR8;=xt{zA%k9sW7^z+&iu=KBUE<SNaw-{rOKIL5jXdLcBvgnE#SB}EzpF&Hq=bi+x(Dr!!u?y&st$=WR6jO><*LF&TVp?i%Ap?1OfYXUwymM}Wu*Kd$<=y}e=5GlB}B{fa9c`eEfu=wJKT|_t0Q1Y$A^a=?E;w&_EjJ=)`YfK-O0T2=EWIvJV+FQH>kZ5;I|$)P348qTb!b8CbZTN<JOAEa_zxto2<<E_V-Jt<Mp+;?2f_5sp>9e@Yy=yobC%X=tFI~5{sT-_`Eh2Rf*Qcp`+5;I`)GCU;7GY4H=Q63fiYC9n>eFg3J=tWtwx<qGCkGfRQ#km>slq+d^tizLtlFIizdbT#W@$r(PKnI1{YUQMicva1{97^Wx`LCK7gmC`+$&Q{1$m)Sy%Jyl4Yi%C1u1cyxU@eRX%ZaLF=6gBFl6R6xm2$+9HY4yC6DRO0Prf;2G5QQA1#um%{Z;u??}w=;*)%V01KU#M?epbAz{7`qx2V)|hDb>v>&W;RSb`Vw5+b7bO`Vt|(-$${pfOCXRCSC2KtB?q=))fiAnkYqV|&UfWnq<jX!(TpZV<zhL`DxYX@Vd6IFQ}|~v85dmF_P!f>V@w~OMXS=yV}CE(-xgu&gDOO_+g@eO5vn~O22g!ar_}7b^8!Uxm3UWIa<tBUSxg|VTG=UPvPHL19R&<6>@EXR$kGOK<jN!?HwWd~8Hb%<--nYxhJpmml9AAAkXb0Na8AdYD?rtl)UVA?tJagVSWa7+j#T1B?I}_e_$w|MZ9J16{n%8Cl3I*zjl=$M&KgR%*BOf3;3R~6{s=?5-0Rl5QXE^fDHx-)97xf3PKDD%_YxpoAC)3Njt@%m2gLj<@nmB7n?+R^fySGG8F!_$n|tKhDQ4CWtqPELDx$qJ)G%29*6_7VEvSST!aOG$G50Kub%7{Lb6V9tp@6C@c6RsV7kFlxd@SLR@uT%@lW>cfQ&EdR^Y03-^`>e{`v&OIN|6*E_PjL=b~QoGaXVmUK}O(6QD=iQqh(qcCy41WrOi!ikCoKlO+pg`pIE*=pgUXY1HEJ=U=Bi1NnUia(x_F#rK9*L6D#KIRWiW-F;znLR`U@hnvfw|djVB=e7uWKnd%&2@&Gxcm~GyRnm{v(p#h}Mv|X%DFXwCK1B}c!t{_B&3t|^-dNvDTk*aoHZP;Du$OQA_2+is+R@HK0(cpDgrMkrtAml)T8gJ!7c1l6qmDS!Q@W*9ZdZN*qUF4+I!Sury|Gm2&AOlNSQX&nd$*}#Jsba-}%EzUIB*8GWBN&CPX7;DPV${ZfXr2l}&AdFCGLJlA<UXmq=oc~u)#XQkou2co>Lw;BwxR~BqI%0S_UgHH+3^x89B4!DTp)A()Q{~j4*?r-fQmmg0aR{spQ&0)o3fOQwHSEI-d@H$yfp7@Hp5n2I(hz8q4--xztw;Mh*f4!1&=UixxY;JI|Bf^5_4@AN4MI}37VH)#u!;@R;b)fJnq%%PY)unk0V>!iUbLnw`!Dl-AyA23;NV~twy{{5LFh;N9h@ED%L8hrJ45!sZAa?1PgR=(q#wTcVjfw<W7v{Eeg2_N}|pPtZnK9y(OHHm|!Fd&N{nd$E3@__ePN=vs$jEkFY!?0A3Nd`b-DtO67%Sh{!TFPTM8uVJ3wWG}b9&Oh>ja9UW23&i`WSI?Zm&^VW$&dkqM;IxEZ&Ik)Qx^E`U0nW3?xyQjHwT#jJ9nxiQ^Op^z1yTGmyIPt1HCk9W;>S==VmJxqa$Rk4_BD|ZGGT?cZdqYaggu2!h<`~bp6!f2MP4{dAnE&V}wk|D&6St60<uc72%Z<rrWMW;%oVX)2`ZECsQZ~|%?cyn|n!Lrv0Iw~n0SU}si1wFJt-b6GREN!L1Z92cD6r81(XAA=z$?cmDwV<vD`<T=NY!+)^#TW`U=EW4^edqGk&BtSK_CL27S)k}YgCRg6u(`i2M)Yt3yq0(*kR2|`80Fp{J1R5uRXeH+p=Po2|zBPIPVibvdLs(99{W_l<rPF)xudt^<TP`#hFe&3+8Z$q{uk~EUg(yjwoec%C<!Uv0C$uOI!y-1Mmc=1>F*qH7~a?3Fp*1A>8;WL-@9=FeR=;bJ-uX!_G?_PS;AFGKLfdrrT;J<%|QU6gg&sQoMk;W}XepW5#Wa!c|N%ZDm)VRmahco{*~-lSW&txn6uJO%&jjQC3U9awuz>06aPovn!R9LKd8uQYh3ck-B5bXfzSP5H=XC3-nbEm(eoj9VzO|d@?H=tR-u#D8rw5)YJTjxy-i#1FOc*T}VmSID{Z!hZy|EW@pXesDXMQ6x+)+qE?<1o3U5A5ja0G3}ZhkZG%f(n1~wF2iv4eK^GJx<<4EDFq}zf$l}jcIm2i9g`7rH&e8Nhd%BF3tvj(Yn+KsIIK968Y;v1_ZeWftFa5{26r8<YG>}Qb*7;D1VH9^wfqiJ0yfr!@@S6#Lt^llCXkb`qPCx7#o_6&}V6+|WvRruiI)uGtXrSm5S2DIlzBGJBxeKU@VNN?X9i~p*y=8Wa7h{PcFoHcO;T(Ru&`I!v8fXV_A0hK|{ApUhsp)Kp*os}G0i0`E67<$xJLDP+R6B+%AjZ|`cX6FnhySK3Rpl%YwzWCa(wT}Lz>N}mQ(mUx)OrYJ9p?sw5_*!P()#kcy{_QeF}uaAF2XdHkYpp7_M5q<I%ECRnE~*>J&U7IlIq+UCn3)be6XY2M6}2gJQL{e6ZkSu&P_nRcG?YW%B{*#*%|uhV|!;odRz|MDXCFQ5NyY2a+2w}!zgk;2$m&od2m}+gp#qBV6poAYCKAKF&*Vn5H|zZU`iVv>k>hbD8JIe(t^zf659%_HD?)=sA`PAkV{;w6cxb~7t?A%lzisrzr(m@X2NtVNJr(GdXooI-kotGSlhd+?18k8xZ)e;pG$BkG}x?^*Rvj!>xnoXBx`+~YY)w%ej5-0jZ#H4W$~{Fue0LQ@C<J5xLZ+QP<hT0Bg--ps<ap;+7E|cR;Tjodu$h3F5Xx&TbT*k*Z3O+`7c<`!v>0I)din8*h@_Eym>I3kPT6E=aKA#g&ec86awe*&e2|!me!Nbv?FsIh`G#4($`rW(Rxujbt-(r%(Of%S5iMTLDqs+D21pvyT}=3WyWw9kk<%0u+l@7-~-6!ORDgxlD=$d7h*eok*jJcKZSmPu#0!Lp#-jcKmj9!9E9L(X>Pt=^7AsE7Oi2q-X$K)7G?5x5~h~Tj;y3fM&N-~y-V>457<b>(6x<slR1*NS`4g8FWSVZ-5b!-`JCA28JF9Nk_D|^3F%h-%q}j+#)bJi*=#oj5*HN+r=%{XiNz76n`Njc#%UDH?I1-Iv$Ig-#;TOEDXKc5_)eQ4hRwE^gXQMy!m<y|ZM-c>)wv3g@kXoE)y!CJ35lT0p(zphh5Q9F@kS{X(?ScH)fK+$JxCnGs|miy+C*-VDWsI{)oQC?K`dFp!aS+t;g$phlz-73V`XltiAiorA6C7Bq!HzWhY~JXkbALoT=<p6bpF%o3NOE?k{7VLy_Hl_qR+uY)PN<gyHA8b&XE;ly%Lh7Dl=VL>g4mWsj>EQ8|k0~A1^;f7NP}9ts4uZ=)z2Dz*0J^5~!xxZ#)#J6(ZQ;@~LWOGA@N6n5w%ze!%3zq-sJv!&;+Uk&1{iNv8t<hTOAYl_q7vcwZZ1!UU{>K*!hnnVChlXU;cM)2$pEz|Zw-x3Ci;&o-9Ib=O6ezKC1w3UcSZIBXQK&TlS=2|^+PVY*fdD^5}Y?`~qr#k)HIu&m#_dDAaZVJ6RNB{dlAH`mPBUcO<}vuRzqH*exPn10E|rv-xcmF&%LQmT?rJW_aT@BQpr0T8FUk;zoV4Y>ugut76JIctv(Kioe)OtH?BblDrDh7udYR><*~S>sA6ImdSQG(V7!52Xg-8tOUw?#QCc(W1}U*QJ}7g&sM%_(*8UZLFoUNqL1}qBle70_bp6MCeA1uTUGD)iAWYHJVvc3%AoCA`XuMdJ({HoB!)iM4%a{^!k%xsI9|Rk@7XE3#BsmB=-#rti5Op8r+$k0K6ocNKaES^g^9Nwzq}K=cY#1xZ1$iH%)=~kP%DAb*Dq=m7M9L;giMxDz65k*a^xOhVDMQqYNQJ4qrm6@a}G3ATZEmCLHf6RKf@gtVcM%VEsm>k*R!d1Wh9SEME6LH8Km`BQ;u$ioxp*W$=pRHIts1MfSS;%th@PQ=BF>5}1ITYf5i*PDg=R&*qAQi=2vU-R{dxp`REA<2f%&c=}eifAvcsLu8g-xd3;W05)HHjgWy<Pd7QYN})cHQ?$sc<~5+>)W3L^r&oe440>;xDQObm!aYvo(&MGQ%arNkhshtZEZu_nFoo!DTfFM-t~=&?!LC_Was0Ji&{L;VO?!&_KdiE@5(p<|;Qsa5eO6}rp<o|7Dqa`UIEd)q){1wQ6FwWv?AAq-s4N24D>^#XMecy=^|-D~Dr<x=g+P~BV=JLN&op5s7`ei$kcgyQmpMb=cJ4{p&>RF-tX^cUG3Cb!fyGohPTKFFptVItBbIQI+z4*_yZ&{iC)T$0sNYG0N`~cOw*nX*+)j)4bS+JR6|MtKkZiIPeJf?7sFV#KnbL&hxyV^z-I0P~tUiHE``#DI0yAtsJ#JevV=QVci)Qca(5n%9J2e3HPsIzwX)ZGPUS3R>Of05$t#c;k3<h74G^kjWP$(2#OJUJlU`{qa9viTCw-bct@ZsS{;xvem{Rx4~U9P(COk=j337+eB%^Bh5Yh#Gpk^2W2V|HAQB9w%#MaDN7Nj&WT7~?Ba7A^w?-F^ycw}TbOy!oaw<Y-V{cN&%(a$xMovEezPaDcOM^&=tw2M2o^kA3-L6rUjjj~<Z%-((V+4~(AfjP*A-*1Z`>vo5u<=HQO;0~vGYh)K-Qo1{cIvFZlm*wf#h{ug_B0h0'
)).decode("utf-8"))

_SELLABLE = ("STRAWBERRY", "MELON", "MILK", "WOOL", "EGG", "TOMATO", "CARROT", "WHEAT", "FERTILIZER")

# Steps of `_TRACE` lookahead used to predict a glut. Stays at 1. Raising it to 3
# measured +3,812 against `route_variant.py` sharing this file's own route -- and
# that is a mirror, where `_TRACE` lookahead predicts the opponent exactly because
# the opponent IS this trace. Re-measured against three independent screened routes
# the same change is worth +59, -421 and +2 with identical win rates. A fresh seed
# band does not fix a structurally wrong opponent; see README.md, "What _front_run
# is actually worth".
_FRONT_RUN_HORIZON = 1
_FRONT_RUN_ITEMS = ("MELON", "STRAWBERRY", "MILK", "WOOL")
_BASE_PRICE = {"MELON": 250, "STRAWBERRY": 120, "MILK": 160, "WOOL": 200}
_GLUT_WEIGHT = {"MELON": 3.5, "STRAWBERRY": 2.0, "MILK": 2.0, "WOOL": 3.2}
_LAST_STEP = -1
_CLONE_CONFIDENCE = 0


def _public_signature(farm):
    """Compact public fingerprint for detecting a mirrored build."""
    counts = {item: 0 for item in (
        "COW", "SHEEP", "GOOSE", "WHEAT", "CARROT", "TOMATO",
        "STRAWBERRY", "MELON", "PASTURE", "COOP", "WEED",
    )}
    for row in farm.get("tiles", []) or []:
        for tile in row or []:
            if not isinstance(tile, dict):
                continue
            for key in ("animal", "crop", "kind"):
                value = tile.get(key)
                if value in counts:
                    counts[value] += 1
                    break
    positions = [farm.get("farmer", [0, 0]), *(farm.get("hands", []) or [])]
    return (
        len(farm.get("hands", []) or []),
        tuple(sorted(farm.get("unlocked_quadrants", []) or [])),
        tuple(sorted(tuple(position) for position in positions)),
        tuple(counts[item] for item in sorted(counts)),
    )


def _signature_distance(left, right):
    distance = abs(left[0] - right[0])
    distance += 3 * abs(len(left[1]) - len(right[1]))
    distance += sum(abs(a - b) for a, b in zip(left[3], right[3]))
    if left[2] != right[2]:
        distance += 2
    return distance


def _update_clone_profile(obs, step):
    global _CLONE_CONFIDENCE
    if step not in (4, 24) and not (step >= 48 and step % 24 == 0):
        return
    farms = obs.get("farms", []) or []
    if len(farms) < 2:
        return
    player = int(obs.get("player", 0) or 0)
    distance = _signature_distance(
        _public_signature(farms[player]),
        _public_signature(farms[1 - player]),
    )
    if distance <= 1:
        _CLONE_CONFIDENCE = min(8, _CLONE_CONFIDENCE + 1)
    elif distance <= 4:
        _CLONE_CONFIDENCE = max(0, _CLONE_CONFIDENCE - 1)
    else:
        _CLONE_CONFIDENCE = max(0, _CLONE_CONFIDENCE - 3)


def _front_run(action, obs, step):
    """Sell one premium line immediately before a clone's expected glut.

    Modified from the reference tier-9 agent: the original returned early when
    the market queue was full, which in practice was every opportunity it had.
    See the comment below. Worth +656 coins of paired margin [+496, +815] over
    200 both-seat seeds against the unmodified agent (62.7% win rate).
    """
    if _CLONE_CONFIDENCE < 2 or _FRONT_RUN_HORIZON <= 0:
        return
    orders = list(action.get("market", []) or [])
    already = {}
    for order in orders:
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            already[order[1]] = already.get(order[1], 0) + max(0, int(order[2] or 0))
    planned = {}
    trace = _TRACE
    end = min(len(trace), step + _FRONT_RUN_HORIZON + 1)
    for future_step in range(step + 1, end):
        distance = future_step - step
        for order in trace[future_step].get("market", []) or []:
            if not (
                isinstance(order, list) and len(order) >= 3
                and order[0] == "SELL" and order[1] in _FRONT_RUN_ITEMS
            ):
                continue
            item = order[1]
            quantity = max(0, int(order[2] or 0))
            if item not in planned:
                planned[item] = [distance, quantity]
            else:
                planned[item][1] += quantity
    shed = (obs.get("private") or {}).get("shed") or {}
    prices = ((obs.get("market") or {}).get("prices") or {})
    choices = []
    for item, (distance, quantity) in planned.items():
        available = max(0, int(shed.get(item, 0) or 0) - already.get(item, 0))
        quantity = min(available, quantity)
        if quantity <= 0:
            continue
        price = float(prices.get(item, _BASE_PRICE[item]) or 0)
        priority = (
            price * quantity * _GLUT_WEIGHT[item]
            + (_FRONT_RUN_HORIZON + 1 - distance) * _BASE_PRICE[item]
        )
        choices.append((priority, item, quantity, price * quantity))
    if not choices:
        return
    _, item, quantity, gross = max(choices)
    if len(orders) < 10:
        orders.append(["SELL", item, quantity])
        action["market"] = orders[:10]
        return
    # Every real front-run opportunity lands on a turn whose queue is already at
    # the ten-slot cap, so returning here disables the function outright:
    # measured over a mirror episode it fired 0 times in 717 calls, with all 11
    # turns that had stock available sitting at exactly ten orders.
    #
    # Displace the least valuable SELL instead -- never a BUY. That is the tier-9
    # lesson and it still binds: sells fund the buys that follow them in the same
    # queue, and hoisting a sell over a later BUY_PRODUCT WHEAT leaves animals
    # unfed for far more than the reordering gains.
    worst = None
    for i, order in enumerate(orders):
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            value = float(prices.get(order[1], 1) or 1) * max(0, int(order[2] or 0))
            if worst is None or value < worst[0]:
                worst = (value, i)
    if worst is not None and worst[0] < gross:
        orders[worst[1]] = ["SELL", item, quantity]
        action["market"] = orders[:10]


def _terminal_liquidation(action, obs, step):
    """Replay-derived safety net: leave no sellable shed inventory at season end."""
    if step < 680:
        return
    shed = (obs.get("private") or {}).get("shed") or {}
    market = action.setdefault("market", [])
    already = {
        order[1]
        for order in market
        if isinstance(order, list) and len(order) >= 2 and order[0] == "SELL"
    }
    for item in _SELLABLE:
        qty = int(shed.get(item, 0) or 0)
        if qty > 0 and item not in already and len(market) < 10:
            market.append(["SELL", item, qty])


def _shed_access(size):
    half = size // 2
    return [(half - 1, half - 1), (half, half - 1), (half - 1, half), (half, half)]


def _move_toward(pos, target, tiles):
    x, y = pos
    tx, ty = target
    choices = []
    if tx < x:
        choices.append(("WEST", (x - 1, y)))
    if tx > x:
        choices.append(("EAST", (x + 1, y)))
    if ty < y:
        choices.append(("NORTH", (x, y - 1)))
    if ty > y:
        choices.append(("SOUTH", (x, y + 1)))
    size = len(tiles)
    for op, (nx, ny) in choices:
        if 0 <= nx < size and 0 <= ny < size and tiles[ny][nx] != "LOCKED":
            return [op]
    return ["PASS"]


def _terminal_action(obs):
    """Observation-driven final-eight-turn harvest/drop/sell controller."""
    player = int(obs.get("player", 0) or 0)
    farm = (obs.get("farms") or [])[player]
    private = obs.get("private") or {}
    tiles = farm.get("tiles") or []
    size = len(tiles)
    positions = [farm.get("farmer", [0, 0]), *(farm.get("hands") or [])]
    inventories = list(private.get("inventories") or [])
    inventories.extend({} for _ in range(len(positions) - len(inventories)))
    sheds = set(_shed_access(size))

    available = {
        (x, y)
        for y, row in enumerate(tiles)
        for x, tile in enumerate(row)
        if isinstance(tile, dict) and int(tile.get("yield_units", 0) or 0) > 0
    }
    actions = []
    pending = {}
    for pos_raw, inventory in zip(positions, inventories):
        pos = tuple(pos_raw)
        inventory = inventory or {}
        load = sum(max(0, int(v or 0)) for v in inventory.values())
        x, y = pos
        tile = tiles[y][x] if 0 <= y < size and 0 <= x < size else None
        if load > 0 and pos in sheds:
            action = ["DROP"]
            for item, count in inventory.items():
                if item in _SELLABLE:
                    pending[item] = pending.get(item, 0) + max(0, int(count or 0))
        elif isinstance(tile, dict) and int(tile.get("yield_units", 0) or 0) > 0:
            action = ["HARVEST"]
            available.discard(pos)
        elif load > 0:
            target = min(sheds, key=lambda q: abs(q[0] - x) + abs(q[1] - y))
            action = _move_toward(pos, target, tiles)
        elif available:
            target = min(available, key=lambda q: (abs(q[0] - x) + abs(q[1] - y), q[1], q[0]))
            available.discard(target)
            action = _move_toward(pos, target, tiles)
        elif isinstance(tile, dict) and tile.get("fertilizer_available", False):
            action = ["COLLECT_FERTILIZER"]
        else:
            action = ["PASS"]
        actions.append(action)

    shed = dict(private.get("shed") or {})
    for item, count in pending.items():
        shed[item] = int(shed.get(item, 0) or 0) + count
    prices = ((obs.get("market") or {}).get("prices") or {})
    sells = [
        (int(shed.get(item, 0) or 0) * int(prices.get(item, 1) or 1), item, int(shed.get(item, 0) or 0))
        for item in _SELLABLE
    ]
    sells = [row for row in sells if row[2] > 0]
    sells.sort(reverse=True)
    market = [["SELL", item, qty] for _, item, qty in sells[:10]]
    if int(obs.get("hour", 0) or 0) <= 1:
        already = int(farm.get("hires_today", 0) or 0)
        for _ in range(min(10 - len(market), max(0, 8 - already))):
            market.append(["HIRE"])
    return {"farmer": actions[0], "hands": actions[1:], "market": market[:10]}


def _base_agent(obs, config=None):
    global _LAST_STEP, _CLONE_CONFIDENCE
    trace = _TRACE
    step = min(int(obs.get("step", 0) or 0), len(trace) - 1)
    if step == 0 or step <= _LAST_STEP:
        _CLONE_CONFIDENCE = 0
    _LAST_STEP = step
    _update_clone_profile(obs, step)
    if step >= 717:
        return _terminal_action(obs)
    action = copy.deepcopy(trace[step])
    _front_run(action, obs, step)
    _terminal_liquidation(action, obs, step)
    return action


# ===========================================================================
# Market-controller overlay
# ===========================================================================
import math as _math

# Per-step remaining sell volume of this field plan: units still to be sold
# between a step and the season end, averaged over three self-play seeds by
# tools/measure_supply.py. Realized volume, not the plan's nominal quantities --
# the route's 78 quantity-1000 SELLs are clamped to whatever the shed holds.
# Regenerate whenever the field plan changes; it is calibrated to one route.
_SUPPLY = json.loads(zlib.decompress(base64.b85decode(
    'c-rlp+iu%95Qg6+*Sz5HFeLXbyKvKBlQrNq5NsEHlA`b48JUV{N0KRtj2nmG_gw^m6~xft=WxUycQ0Qz_xrm){x>Lvk@iN^l~sf45Ekes#7dfvp|>AgU0JBB^L52gSy@*Lbu?<eTK*m?Gf!|=QeIa2S5?q6m1Xp%jHrjTm<ZR=gbe)(?X;TycYw>%v;VCyD$p~0o%*1UIvm&f%bKVT3&g0rtcrro*82_|z?lo6@6p2Y*F=AP5_!aT0|i|nG^CK<#ob@`yWN&UF@O=xX0xIa-$BzH6{<_~+}i{jjT=Ii!8_sYImg5Xxfqj+4n36rtgu4IEVti2-|x4S<rL++Mx)VaG#a-ESCdNMGDjaX{@w5HU;f<ecK>nIut7AN&1UnnSz<lRCDPB@)>VarP(yuCx|4M?2=tr{uudP&gmE4H-nj{FA_WNyQO*NyKrS@EJdGY!xwnFkYhya9GUReAeNNKnq?!=A#Wt5<gxAB+7dM3!=(>eBC#+q8Ji!D(C%?ffpeab&RnTdF#0?|M4vL`9o2TtRls@S~Xf!?xbmuwTE4X)x;Ro3WV;5uN#<7<=Lh|sXZ`*Br<UtSJ&BFut3DGU6*=#n)Rm~}liK?jlSZbd%$<8rtoINiD;F+e9a-D#AcEyRBs;UMff)+t7Cr(<RE1h`Z+<dUd3a83|D9~^b2h~!fu-IV)UCb61!V|fI=%qk6pY%c-M&VGQ2eLSshd>tLb<i1dtnWNN{mog^(e>JFHjkqEoOX*4W6HO_W~}$JU*v$8kJf6Vs+?RGEUwPCdoH-bImoWdIi>pJbv7y~>7Ff3O<*`m<s!TIq))?-6d2~?yS%g*-2)?wVTRvhi>QQ&;1q=M35UfqI};;l<`to1%D$=E&%_Cu*+gs%Q4!4xY`IW^@`5HpOq#(clIfZ7E14(o;+#*&sUu@X^O&kmp9o*J+o$%HVzb(tdG%-1w<1>tZivD6u&<1qStl`tIX<;7VZ*!NmI9|y!4?7vk){sUW4q*V6+rO5CadAxqJO7Wd0z;)0)ECYC!-HfUpBk_<J04}&5k?v0|m^hiBYpsy<VDr)f1z3#5FtI=y6?$`h~g)O`@8RrXMudRLBz<yHGPA9UCF(KK5tg4DEm_F=q!KHzFOMW|s$bR7Lso@+jT<$Mt8bL^#M(#!2-uL00v3x1U;eUCvln^p%9;?nQJyRdZ2Ma>iosP^WiEVNAQy*kN9M0hbGxx{9SXH%PhA8$Su%(itegs>b^st{0~Dzol?&w{wbo<8YO3StfN$)?Eikw+W-;WDZW4KYszTCG|l'
)).decode("utf-8"))

_I0 = 10000
_PRICE_FLOOR = 1
_MP = {
    "WHEAT": (25, 400, "sqrt", 0.80, "log", 0.20),
    "CARROT": (35, 450, "log", 0.20, "sqrt", 0.70),
    "TOMATO": (60, 200, "linear", 0.40, "sqrt", 0.60),
    "STRAWBERRY": (120, 100, "sqrt", 0.70, "linear", 1.60),
    "MELON": (250, 300, "log", 0.20, "sq", 3.60),
    "EGG": (50, 332, "linear", 0.40, "log", 0.20),
    "MILK": (160, 122, "sqrt", 0.60, "linear", 1.60),
    "WOOL": (200, 105, "log", 0.20, "sq", 3.20),
    "FERTILIZER": (100, 200, "linear", 0.40, "linear", 0.40),
}
_SHOP_DEMAND = {
    "BAKERY": ("EGG", "WHEAT"),
    "PIZZA_SHOP": ("MILK", "TOMATO", "WHEAT"),
    "BRUNCH_SPOT": ("EGG", "WHEAT", "STRAWBERRY"),
    "YARN_STORE": ("WOOL",),
    "ICE_CREAM_SHOP": ("STRAWBERRY", "MILK", "WHEAT"),
    "PET_CAFE": ("CARROT",),
    "SMOOTHIE_SHOP": ("STRAWBERRY", "MILK"),
    "FARMERS_MARKET": ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY"),
}
_CENTER_ITEMS = tuple(k for k in _MP if k != "FERTILIZER")
# Shop instances the town will ever unlock; the draw is with replacement, so
# this caps the count, not the variety.
_MAX_SHOP_INSTANCES = 8

# Products the controller owns, mapped to a reservation price expressed as a
# fraction of base price. Everything else keeps the tape's schedule untouched.
_RESERVE = {}
# Sort SELL orders by gross value so the most valuable sale takes the earliest
# slot; market slots resolve index by index across both players.
_SORT_SELLS = True
# Ranking key for slot placement: "gross", "unit" or "impact".
_SORT_KEY = 'impact'
# True places promoted sells ahead of buys/hires; False keeps the tape's layout.
_SELLS_FIRST = False
# Only these products may be promoted into early slots. Empty means all.
_PROMOTE = ('MILK', 'WOOL', 'STRAWBERRY', 'MELON', 'EGG', 'TOMATO', 'CARROT', 'FERTILIZER')
# Extra slot priority for a product whose remaining supply outruns the town's
# remaining appetite. Such a product is a race, not a hold: its price will only
# fall, so the units sold before the opponent's are the only ones worth much.
# Ranking purely by current price gets this backwards — a already-crashed product
# looks unimportant precisely when beating the opponent to the floor matters most.
# Route-specific: swept on each field plan, because the glut term it scales reads
# _SUPPLY, which is calibrated to one route. On the 110000384 route 0.0 beats 1.5
# by +210 [+111, +310] at 72.5% over 40 paired seeds (band 20000), and 2.0 loses
# -42 while 1.0 is +39 and indistinguishable from 1.5 -- so the hook is off until
# the layer is rebuilt against this route's rhythm.
_RACE_WEIGHT = 0.0
# Products that may be promoted only from this step onward. Selling wheat early
# lowers the price an opponent pays for feed, which can rescue a cash-starved
# rival; deferring wheat promotion keeps that pressure on during the early game
# when starvation actually bites.
_PROMOTE_AFTER = {}
# Products promoted only while the opponent's public money is at least this much.
# A rival near insolvency is the one most helped by our extra supply, so we hold
# that pressure on until they are clearly solvent.
_PROMOTE_IF_OPP_MONEY = {'WHEAT': 200.0}
# Force selling once the shed reaches this load, protecting end-of-day drops.
_SHED_PRESSURE = 80
# Reservation decays linearly to zero across this window, spreading liquidation.
_RAMP_START = 576
_RAMP_END = 716

_SUPPLY_DRIVER = {
    "MILK": ("animal", "COW"),
    "WOOL": ("animal", "SHEEP"),
    "EGG": ("animal", "GOOSE"),
    "FERTILIZER": ("animal", None),
    "STRAWBERRY": ("crop", "STRAWBERRY"),
    "MELON": ("crop", "MELON"),
    "WHEAT": ("crop", "WHEAT"),
    "CARROT": ("crop", "CARROT"),
    "TOMATO": ("crop", "TOMATO"),
}


def _mshape(func, x):
    if func == "linear":
        return x
    if func == "sq":
        return x * x
    if func == "sqrt":
        return _math.sqrt(x)
    if func == "log10":
        return _math.log10(1.0 + x)
    return _math.log(1.0 + x)


def _mprice(item, inventory):
    """Exact port of the engine's market_price."""
    base, throughput, below_f, below_t, above_f, above_t = _MP[item]
    if inventory < _I0:
        amp = below_t * base / _mshape(below_f, throughput)
        value = base + amp * _mshape(below_f, _I0 - inventory)
    else:
        amp = above_t * base / _mshape(above_f, throughput)
        value = base - amp * _mshape(above_f, inventory - _I0)
    return max(_PRICE_FLOOR, int(round(value)))


def _shop_pull(name, item):
    """Units of `item` one instance of shop `name` takes per consumption tick."""
    products = _SHOP_DEMAND.get(name) or ()
    if item not in products:
        return 0
    return 2 if len(products) == 1 else 1


def _remaining_drain(item, step, shops):
    """Units of `item` the town consumes between `step` and the season end.

    Exact for the shops already standing: every instance in `unlocked_shops`
    pulls one of each of its products on steps divisible by `townShopSellInterval`
    (4), single-product shops pull two, and the town center pulls one of every
    non-fertilizer product on steps divisible by `townCenterSellInterval` (24),
    flat for the whole season. The shop list is drawn *with replacement*, so a
    repeated name is real extra demand and must not be deduplicated.

    Instances still to come are credited at the mean pull of a uniform draw from
    the day they are expected to appear -- one every three days, capped at eight.
    That is the only modelled part; the draw is seeded and cannot be known ahead.

    This replaces a pre-cutover model that ticked the center every 12 steps with
    multipliers rising to 4x late in the season. The engine does neither, and the
    error ran about 4.7x over a full season, all of it on the side that makes a
    product look absorbable when it is not.
    """
    if item == "FERTILIZER":
        return 0.0  # neither the shops nor the town center consume fertilizer
    instances = list(shops or ())
    live = sum(_shop_pull(name, item) for name in instances)
    mean_pull = sum(_shop_pull(name, item) for name in _SHOP_DEMAND) / len(_SHOP_DEMAND)
    known = len(instances)
    is_center = item in _CENTER_ITEMS
    total = 0.0
    for s in range(step, 720):
        if s % 4 == 0:
            expected = min(_MAX_SHOP_INSTANCES, max(known, s // 24 // 3))
            total += live + mean_pull * (expected - known)
        if is_center and s % 24 == 0:
            total += 1
    return total


def _count_driver(farm, kind, name):
    total = 0
    for row in farm.get("tiles") or []:
        for tile in row or []:
            if not isinstance(tile, dict):
                continue
            if kind == "animal":
                animal = tile.get("animal")
                if animal and (name is None or animal == name):
                    total += 1
            elif tile.get("kind") == "PLANT" and tile.get("crop") == name:
                total += 1
    return total


def _opponent_scale(obs, item):
    """Opponent's expected remaining supply of `item`, relative to ours."""
    driver = _SUPPLY_DRIVER.get(item)
    if driver is None:
        return 1.0
    farms = obs.get("farms") or []
    if len(farms) < 2:
        return 1.0
    me = int(obs.get("player", 0) or 0)
    kind, name = driver
    mine = _count_driver(farms[me], kind, name)
    theirs = _count_driver(farms[1 - me], kind, name)
    if mine <= 0:
        return 1.0 if theirs > 0 else 0.0
    return max(0.0, min(2.0, theirs / float(mine)))


def _reserve_price(item, step, obs, shops):
    """Reservation price for one unit of `item`.

    A fixed fraction of base price, decayed linearly to zero over the
    liquidation ramp, and scaled down when the town's remaining appetite cannot
    absorb the supply still to come: a structurally oversupplied product is a
    race to sell, not something to hold.
    """
    base = _MP[item][0]
    frac = _RESERVE[item]
    if step >= _RAMP_START:
        span = float(max(1, _RAMP_END - _RAMP_START))
        frac *= max(0.0, (_RAMP_END - step) / span)
    drain = _remaining_drain(item, step, shops)
    supply = float(_SUPPLY.get(item, [0] * 721)[min(step, 720)])
    ahead = supply * (1.0 + _opponent_scale(obs, item))
    if ahead > 0.0:
        frac *= min(1.0, drain / ahead)
    return base * frac


def _plan_sells(obs, step, slots, short_of_cash):
    """Choose SELL orders for the controlled products."""
    if slots <= 0:
        return []
    shed = (obs.get("private") or {}).get("shed") or {}
    inventory = ((obs.get("market") or {}).get("inventory") or {})
    shops = (obs.get("town") or {}).get("unlocked_shops") or []
    load = sum(max(0, int(v or 0)) for v in shed.values())
    forced = load >= _SHED_PRESSURE or short_of_cash > 0

    candidates = []
    for item in _RESERVE:
        held = int(shed.get(item, 0) or 0)
        if held <= 0:
            continue
        inv = int(inventory.get(item, _I0) or _I0)
        if forced:
            units = held
        else:
            reserve = _reserve_price(item, step, obs, shops)
            units = 0
            while units < held and _mprice(item, inv + units) >= reserve:
                units += 1
        if units > 0:
            candidates.append((_mprice(item, inv) * units, item, units))
    candidates.sort(reverse=True)
    return [["SELL", item, units] for _, item, units in candidates[:slots]]


def _cash_needed(orders, obs):
    """Coins this turn's buy orders require."""
    seeds = {"WHEAT": 10, "CARROT": 20, "TOMATO": 50, "STRAWBERRY": 100, "MELON": 80}
    animals = {"GOOSE": 300, "COW": 400, "SHEEP": 500}
    prices = ((obs.get("market") or {}).get("prices") or {})
    total = 0
    for order in orders:
        if not isinstance(order, list) or not order:
            continue
        op = order[0]
        if op == "BUY_SEED" and len(order) >= 3:
            total += seeds.get(order[1], 0) * int(order[2] or 0)
        elif op == "BUY_ANIMAL" and len(order) >= 3:
            total += animals.get(order[1], 0) * int(order[2] or 0)
        elif op == "BUY_PRODUCT" and len(order) >= 3:
            total += int(prices.get(order[1], 50) or 50) * int(order[2] or 0)
        elif op == "BUY_LAND":
            total += 4000
    return total


def _race_factor(item, step, obs):
    """1.0 when the town can absorb everything still coming, higher when not."""
    if _RACE_WEIGHT <= 0.0:
        return 1.0
    shops = (obs.get("town") or {}).get("unlocked_shops") or []
    drain = _remaining_drain(item, step, shops)
    supply = float(_SUPPLY.get(item, [0] * 721)[min(step, 720)])
    ahead = supply * (1.0 + _opponent_scale(obs, item))
    if ahead <= 0.0:
        return 1.0
    glut = max(0.0, 1.0 - drain / ahead)
    return 1.0 + _RACE_WEIGHT * glut


def _sell_priority(order, obs, step=0):
    """Rank a SELL order for slot placement; higher goes into an earlier slot.

    Market slots resolve index by index across both players, so an order in an
    earlier slot is priced before the opponent's matching order in a later slot.
    ``gross`` ranks by revenue at stake. ``impact`` ranks by how much revenue is
    actually lost by going second, which is the quantity times this order's own
    price impact — that promotes steep premium curves (wool, melon, milk) over
    large but nearly flat staple sales (wheat, egg).
    """
    if not (isinstance(order, list) and len(order) >= 3 and order[0] == "SELL"):
        return -1.0
    item = order[1]
    try:
        qty = int(order[2] or 0)
    except (TypeError, ValueError):
        return -1.0
    if qty <= 0 or item not in _MP:
        return -1.0
    inventory = ((obs.get("market") or {}).get("inventory") or {})
    inv = int(inventory.get(item, _I0) or _I0)
    unit = _mprice(item, inv)
    held = int(((obs.get("private") or {}).get("shed") or {}).get(item, 0) or 0)
    qty = min(qty, held) if held > 0 else qty
    race = _race_factor(item, step, obs)
    if _SORT_KEY == "unit":
        return float(unit) * race
    if _SORT_KEY == "impact":
        return float(qty) * float(unit - _mprice(item, inv + qty)) * race
    return float(unit) * float(qty) * race


def _hire_run_cost(hires_already_today, count):
    """Cost of the next `count` hires. The engine prices the n-th hire of a day at
    fib(n) with fib starting 1, 1, 2, 3, 5 -- so a morning's first hands are nearly
    free and promoting them past a seed order costs almost nothing."""
    total = 0
    a, b = 1, 1
    for _ in range(max(0, int(hires_already_today))):
        a, b = b, a + b
    for _ in range(max(0, int(count))):
        total += a
        a, b = b, a + b
    return total


def _cash_raised(orders, obs):
    """Coins this turn's sell orders bring in, priced off the shared curve.

    Deliberately optimistic: it quotes every unit at the current inventory rather than
    sliding the price down as the sale proceeds, so it over-states proceeds slightly.
    That is the safe direction here -- over-stating the purse makes the labour guard
    *less* likely to fire, and firing when the queue was solvent is the failure mode
    that costs games.
    """
    total = 0.0
    inventory = ((obs.get("market") or {}).get("inventory") or {})
    for order in orders:
        if not (isinstance(order, list) and len(order) >= 3 and order[0] == "SELL"):
            continue
        item = order[1]
        if item not in _MP:
            continue
        total += _mprice(item, int(inventory.get(item, _I0) or _I0)) * int(order[2] or 0)
    return total


def _fund_labour(action, obs):
    """Keep the day's hires affordable when the queue's buys would eat the purse.

    The engine resolves a turn's market queue in order and silently drops any order
    the farm cannot pay for, and it clears every hand at end of day -- so all agents
    re-hire each morning. This route opens 29 of its days with BUY_SEED orders ahead
    of its HIREs. With cash to spare that ordering is free. Without it the seeds take
    the money, the hires fail, and a farm with no hands earns too little to buy the
    next morning's labour either: one in thirty in-band panel games spiralled that way
    to a bank of ~0.

    Sells keep the front of the queue. They fund everything behind them in the same
    queue, which is the tier-9 lesson and it still binds -- this only lifts HIRE past
    the discretionary buys, and only when the arithmetic says those buys would starve it.
    """
    try:
        if int(obs.get("step", 0) or 0) >= 717:
            return action          # terminal liquidation; labour no longer pays back
        orders = list(action.get("market") or [])
        sells, hires, rest = [], [], []
        for order in orders:
            op = order[0] if isinstance(order, list) and order else None
            (sells if op == "SELL" else hires if op == "HIRE" else rest).append(order)
        if not hires or not rest:
            return action
        farms = obs.get("farms") or []
        player = int(obs.get("player", 0) or 0)
        farm = farms[player] if player < len(farms) else {}
        head = []
        for order in orders:
            if isinstance(order, list) and order and order[0] == "HIRE":
                break
            head.append(order)
        # A SELL ahead of the hires funds them, so it has to be credited or the guard
        # fires on queues that were never in trouble -- 29 of this route's mornings open
        # with a sell, and treating those as starvation perturbed healthy games and cost
        # two of them outright.
        purse = (float(farm.get("money", 0) or 0)
                 + _cash_raised(head, obs)
                 - _cash_needed(head, obs))
        if purse >= _hire_run_cost(farm.get("hires_today", 0), 1):
            return action          # the first hire is funded: leave the route's order alone
        action["market"] = (sells + hires + rest)[:10]
    except Exception:
        pass
    return action


def _market_agent(obs, config=None):
    action = _base_agent(obs, config)
    try:
        step = int(obs.get("step", 0) or 0)
        if step >= 717:
            return action  # proven terminal controller; leave untouched
        orders = list(action.get("market") or [])
        keep = [
            order for order in orders
            if not (
                isinstance(order, list) and len(order) >= 2
                and order[0] == "SELL" and order[1] in _RESERVE
            )
        ]
        player = int(obs.get("player", 0) or 0)
        money = float(((obs.get("farms") or [{}])[player]).get("money", 0) or 0)
        short = max(0.0, _cash_needed(keep, obs) - money)
        sells = _plan_sells(obs, step, 10 - len(keep), short)
        if not _SORT_SELLS:
            action["market"] = (sells + keep)[:10]
            return action

        def is_sell(o):
            return isinstance(o, list) and o and o[0] == "SELL"

        opp_money = None
        if _PROMOTE_IF_OPP_MONEY:
            farms = obs.get("farms") or []
            if len(farms) > 1:
                opp_money = float(farms[1 - player].get("money", 0) or 0)

        def promotable(o):
            if not is_sell(o):
                return False
            item = o[1]
            if item in _PROMOTE_IF_OPP_MONEY:
                if opp_money is None:
                    return False
                return opp_money >= _PROMOTE_IF_OPP_MONEY[item]
            if item in _PROMOTE_AFTER:
                return step >= _PROMOTE_AFTER[item]
            return not _PROMOTE or item in _PROMOTE

        # Only promotable sells compete for the earliest slots. WHEAT and
        # FERTILIZER are the only products an opponent can BUY_PRODUCT, so
        # promoting those ahead of their buys would lower the price they pay for
        # feed; those sells are deliberately left in their tape position, where
        # the opponent's buys have already drained inventory and lifted the price.
        merged = [o for o in sells if promotable(o)] + [o for o in keep if promotable(o)]
        merged.sort(key=lambda o: -_sell_priority(o, obs, step))
        rest = [o for o in sells if not promotable(o)] + [o for o in keep if not promotable(o)]
        if _SELLS_FIRST:
            action["market"] = (merged + rest)[:10]
        else:
            # Keep the tape's slot layout: sorted sells refill the slots that
            # already held promotable sells; every other order stays put.
            out = []
            queue = list(merged)
            for order in keep:
                out.append(queue.pop(0) if (promotable(order) and queue) else order)
            out.extend(queue)
            action["market"] = out[:10]
        return action
    except Exception:
        return action


# kaggle_environments loads a file agent as `[v for v in env.values() if callable(v)][-1]`
# -- the LAST callable defined, not the one named `agent`. So this stays at the bottom of
# the file, and anything defined after it silently becomes the submission. A guard in
# tests/test_entrypoint.py asserts that; do not move this without reading it.
def agent(obs, config=None):
    """c27 with its SELL layer partially replaced by the market controller."""
    return _fund_labour(_market_agent(obs, config), obs)

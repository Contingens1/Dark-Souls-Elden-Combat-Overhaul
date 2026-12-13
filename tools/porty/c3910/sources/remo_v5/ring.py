"""REMO-only floor layers. Preserve the donor FXR graph and all gameplay effects."""
from xml.etree import ElementTree as ET
from settings import require, RING_FRAMES, RING_RADIUS

END=RING_FRAMES/30
# Source DDS radial peaks (fraction of half width). Width in FXR is the full side.
# Each profile is texture, peak radius, warm RGB, peak alpha.
LAYERS={
    ("1048","1"):("1048",.86,(3.0,.62,.09),.77),     # diffuse outer heat
    ("1005","1"):("2011",.86,(2.3,.66,.08),.56),     # three ragged arcs
    ("1005","2"):("2013",.825,(2.6,.79,.12),.76),    # unbroken incandescent rim
    ("51005","1"):("51005",0.,(1.7,.74,.22),.34),    # brief local glint
}

def envelope(field,points):
    ticks=field.find("Ticks")
    require(ticks is not None,"Missing alpha sequence")
    ticks.clear()
    for t,value in points:
        ET.SubElement(ticks,"FloatTick",Time=str(t),Value=str(value))

# All visual sizes, opacity, particle counts, decay and color below are estimates.
# Preserve native call graph, including dormant layers, to avoid changing FXR links.
def fade(a,fx,life,alpha,rise=.15,hold=.45):
    fx._rescale_duration(a,life)
    a.find("DurationMult").text="1"
    a.find("LifetimeVariance").text="0"
    field=a.find("Color2A")
    if field.find("Ticks") is None:
        field.clear()
        field.set(fx.XSI,"FloatSequence")
        ET.SubElement(field,"Ticks")
    envelope(field,[(0,0),(life*rise,alpha),(life*hold,alpha*.8),(life,0)])

def tint(a,fx,rgb,mult=1):
    for ch,val in zip("RGB",rgb):
        fx._set_const_float(a.find("DS1RData/DS1R_ColorMod"+ch),val)
    fx._set_const_float(a.find("DS1RData/DS1R_ColorModMult"),mult)

def channels(root):
    for call in root.iter("FXNode"):
        if call.findtext("EffectID")!="2023":continue
        nodes=call.findall("Container/FXNodes/FXNode")
        yield (nodes[6].find("Ticks/IntTick"),*(n.find("Container/ActionData") for n in nodes[11:14]))

def tune_burst(root,assets,fx,which,rich):
    impact,split,embers=which==313,which==316,which==317
    require(all(f"s{int(tex):05}.tpf" in assets for tex,_,_,_ in LAYERS.values()),"Missing ring texture")
    seen=set()
    for a in root.iter("ActionData"):
        kind=a.get(fx.XSI,"")
        if kind=="ParticleAppearanceBillboardActionData59":
            key=(a.findtext("TextureID"),a.findtext("OrientationMode"))
            require(key in LAYERS and key not in seen,"Unexpected radial layer")
            seen.add(key)
            tex,peak,rgb,opacity=LAYERS[key]
            ticks=a.findall("ScaleX/Ticks/Float3Tick")
            require(len(ticks)==2 and abs(float(ticks[-1].get("Time"))-.7)<.001,"Ring donor changed")
            if not impact:
                for tick in ticks:tick.set("X","0")
                envelope(a.find("ColorA"),[(0,0),(.7,0)])
                continue
            a.find("TextureID").text=tex
            a.find("OrientationMode").text="2" if peak else "1"
            opacity*=1.17 if rich else 1.
            if peak:
                ticks[-1].set("X",fx._fmt(2*10.2/peak))
                ET.SubElement(a.find("ScaleX/Ticks"),"Float3Tick",Time=fx._fmt(END),
                              X=fx._fmt(2*RING_RADIUS/peak),Y=".785398",Z=".785398")
                alpha=[(0,.35*opacity),(.07,opacity),(.75,opacity*.92),(1.06,opacity*.72),(END,0)]
            else:
                for tick in ticks:tick.set("X","2.4" if rich else "2.25")
                alpha=[(0,0),(.04,opacity),(.1,opacity*.45),(.18,0),(.7,0)]
            envelope(a.find("ColorA"),alpha)
            for channel,value in zip("RGB",rgb):
                fx._set_const_float(a.find("Color"+channel),1.)
                fx._set_const_float(a.find("DS1RData/DS1R_ColorMod"+channel),value)
            for suffix in ("A","Mult"):
                fx._set_const_float(a.find("DS1RData/DS1R_ColorMod"+suffix),1.)
        if kind=="ParticleAppearanceRadialBlurActionData107":
            for tag in ("Scale1X","Scale1Y","Scale1Z","ColorA"):fx._set_const_float(a.find(tag),0.)
    require(seen==LAYERS.keys(),"Incomplete ring")
    for action in root.iter("FXNode"):
        nodes=action.findall("./Container/FXNodes/FXNode")
        if impact and action.findtext("EffectID")=="2101" and nodes[0].get("Tick")=="0.7":
            nodes[0].set("Tick",fx._fmt(END))
        if action.get("ActionType")=="35":
            for node in nodes[:3]:
                require(node.get(fx.XSI)=="FloatNode","Expected fixed emitter offset")
                node.set("Value","0")
            for tag in ("OffsetX","OffsetY","Unk6"):
                field=action.find("Container/Modifier/"+tag)
                if field is not None:field.text="0"
        if action.get("ActionType")=="24":
            if impact:curve=[(0,.16),(.045,1.),(.21,.5),(.65,.22),(1.32,0.)]
            elif split:curve=[(0,0),(.035,.48),(.18,0)]
            else:curve=[(0,0),(.09,.27),(.38,.16),(.78,0.)]
            for channel in nodes[:2]:
                ticks=channel.find("Ticks")
                ticks.clear()
                for time,alpha in curve:
                    ET.SubElement(ticks,"ColorTick",Time=str(time),R="1.65" if rich else "1.45",
                                  G="0.54",B="0.10",A=str(alpha))
            radius=5.8 if impact else 2.0 if split else 3.9
            for tick in nodes[2].iter("FloatTick"):tick.set("Value",str(radius))
    for j,(count,a,emit,move) in enumerate(channels(root)):
        tex=a.findtext("TextureID")
        def set_value(parent,tag,value):
            require(fx._set_const_float(parent.find(tag),value),tag)
        def size(value):
            a.find("Scale1X").set("Base",str(value))
        if tex=="20016":
            # Two cones, with lower velocities on the smouldering floor.
            count.set("Value",str((8 if rich else 5) if impact else (2 if rich else 1)))
            size((.094 if rich else .078) if impact else .066)
            speed=(4.5,2.7) if impact else (3.,1.7) if split else (1.3,.8)
            emit.find("EmitterSpeed").set("Base",str(speed[j]))
            set_value(emit,"EmitterDegree",64 if impact else 102)
            set_value(move,"Gravity",3.2 if impact else 2. if split else -.55)
            fade(a,fx,.48 if impact else .32 if split else .74,.88,.04,.32)
            tint(a,fx,(2.3,1.08,.38),1.6)
        elif tex=="20036":
            count.set("Value","2" if rich and not split else "1")
            size(.64 if impact else .44 if split else .38)
            set_value(emit,"EmitterRadius",1.3 if impact else .28 if split else .94)
            emit.find("EmitterSpeed").set("Base","1.45" if impact else ".68")
            fade(a,fx,.86 if impact else .36 if split else .72,.28 if rich else .19)
            tint(a,fx,(1.24,.64,.31))
        elif a.findtext("ModelID")=="801" and split:
            # One short burst of spinning bark at the break, with gravity and a faded tail.
            a.find("ModelID").text="30046"
            count.set("Value","3")
            size(.83)
            set_value(emit,"EmitterRadius",.24)
            emit.find("EmitterSpeed").set("Base","4.1")
            set_value(move,"Gravity",9.8)
            fade(a,fx,.43,1.,.04,.67)
            tint(a,fx,(1.48,.78,.32),1.22)
        elif tex=="20030":
            count.set("Value","3" if rich else "2")
            size((.34 if rich else .27) if impact else (.18 if split else .22))
            set_value(emit,"EmitterRadius",.36 if impact else .2 if split else .48)
            emit.find("EmitterSpeed").set("Base","1.15" if impact else ".48")
            fade(a,fx,.37 if impact else .24 if split else .73,.68 if rich else .51)
            tint(a,fx,(2.4,1.05,.34))
        else:
            # Silence the two original 20 m plumes and the stock rock emitter.
            count.set("Value","1")
            set_value(a,"Color2A",0.)
            set_value(a,"Scale1X",0.)

def tune_front(root,fx,which,rich):
    # Alternate tongues. A second detached layer trails each attached core.
    tall=which==318
    for count,a,emit,move in channels(root):
        core=a.findtext("TextureID")=="20030"
        if core:
            a.find("AttachedBool").text="1"
            fx._rescale_duration(a,.34 if rich else .30)
            fx._scale_field(a.find("Scale1X"),1.29 if rich else 1.13)
            fx._scale_field(a.find("Scale2Y"),(.80 if tall else .54) if rich else (.70 if tall else .47))
            fx._scale_field(a.find("Color2A"),.77 if rich else .69)
            tint(a,fx,(3.4,1.83,.65))
        else:
            # Use the donor's cone with the same flame sheet and animation cells as
            # its core. Unattached puffs lag behind rather than riding the point.
            a.find("TextureID").text="20030"
            a.find("AnimFrameTotalCount").text="40"
            a.find("AnimFrameInitial").set("Max","8")
            a.find("AttachedBool").text="0"
            count.set("Value","1")
            a.find("Scale1X").set("Base","1.05" if rich else ".83")
            emit.find("EmitterSpeed").set("Base","1.1")
            fx._set_const_float(move.find("Gravity"),-.48)
            for tick in move.findall("FollowRate/Ticks/Float3Tick"):tick.set("X","0")
            for tag,h in (("Scale2X",1.58),("Scale2Y",.80 if tall else .61)):
                envelope(a.find(tag),[(0,.3),(.08,h),(.35,h*.85),(.5,.2)])
            fade(a,fx,.39 if rich else .32,.40 if rich else .27,.23,.46)
            tint(a,fx,(2.65,1.2,.43))
    for a in root.iter("ActionData"):
        if a.get(fx.XSI)=="ParticleAppearanceBillboardActionData59":
            for k in ("ScaleX","ScaleY"):fx._scale_field(a.find(k),.30)
    for action in root.findall('.//FXNode[@ActionType="24"]'):
        nodes=action.findall("./Container/FXNodes/FXNode")
        for tk in nodes[2].findall("Ticks/FloatTick"):tk.set("Value","1.8" if rich else "1.55")
        for node in nodes[:2]:
            for tk in node.findall("Ticks/ColorTick"):tk.attrib.update(R=".42",G=".116",B=".018")

def check_front(doc,fx):
    parts=[a for _,a,_,_ in channels(doc)]
    require(len(parts)==2 and {a.findtext("AttachedBool") for a in parts}=={"0","1"} and
            all(a.findtext("TextureID")=="20030" and float(a.findtext("Duration"))<=.4 for a in parts),
            "Missing wake or attached fire")

def check_burst(doc,fx,which,rich):
    layers=[a for a in doc.iter("ActionData") if a.get(fx.XSI)=="ParticleAppearanceBillboardActionData59"]
    require(len(layers)==4,"Ring graph changed")
    for a in layers:
        scale=a.findall("ScaleX/Ticks/Float3Tick")
        fade=[(float(k.get("Time")),float(k.get("Value"))) for k in a.findall("ColorA/Ticks/FloatTick")]
        require(fade[-1][1]==0,"Missing fade")
        if which!=313:
            require(all(float(k.get("X"))==0 for k in scale),"Unexpected secondary flash")
            continue
        tex=a.findtext("TextureID")
        peak=next(p for t,p,*_ in LAYERS.values() if tex==t)
        if peak:
            require(a.findtext("OrientationMode")=="2" and len(scale)==3 and
                    abs(float(scale[1].get("X"))*peak/2-10.2)<.002 and
                    abs(float(scale[-1].get("X"))*peak/2-RING_RADIUS)<.002 and
                    abs(float(scale[-1].get("Time"))-END)<.001,"Ring no longer follows the flames")
        else:
            require(max(float(t.get("X")) for t in scale)<=2.41 and all(v==0 for t,v in fade if t>=.17),
                    "Flash must stay small")
    parts=list(channels(doc))
    require(len(parts)==7 and sum(a.findtext("ModelID")=="30046" for _,a,_,_ in parts)==int(which==316),
            "Missing or unexpected wood model")
    for _,a,_,_ in parts:
        if a.findtext("TextureID1") or a.findtext("ModelID")=="801":
            require(float(a.find("Scale1X").get("Value"))==0,"Unwanted plume or gravel")
        else:
            require(float(a.findall("Color2A/Ticks/FloatTick")[-1].get("Value"))==0,"Particle fade")
    blur=doc.find('.//FXNode[@ActionType="107"]/Container/ActionData')
    require(float(blur.find("ColorA").get("Value"))==0 and float(blur.find("Scale1X").get("Value"))==0,"Blur")
    print("FX round trip",which,"rich" if rich else "moderate","validated")


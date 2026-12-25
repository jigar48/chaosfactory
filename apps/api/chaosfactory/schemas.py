"""Pydantic mirror of the canonical storyboard contract (engine/core/types.ts). Structure is enforced here,
semantics by the core. tests/api/test_contract.py keeps both sides equal."""
from typing import Annotated, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field
class M(BaseModel): model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
Num = float; Place = Union[str, Annotated[list[Num], Field(min_length=2, max_length=3)]]; Facing = Union[Num, str]; Id = Annotated[str, Field(max_length=80)]; T = Annotated[float, Field(ge=0, le=60)]; Dur = Optional[Annotated[float, Field(gt=0, le=30)]]; Hand = Optional[Literal['L', 'R', 'both', 'over', 'head']]
class Cast(M): id: Id; character: Id; at: Place; facing: Optional[Facing] = None; expression: Optional[str] = None; scale: Optional[Num] = None; hidden: Optional[bool] = None
class Prop(M): id: Id; asset: Id; at: Optional[Place] = None; on: Optional[Id] = None; rot: Optional[Num] = None; scale: Optional[Num] = None; hidden: Optional[bool] = None; heldBy: Optional[Id] = None; hand: Hand = None
class Scene(M): start: T; environment: Id; lighting: Optional[str] = None; palette: Optional[int] = None; variant: Optional[int] = None
class Shot(M): start: T; dur: Annotated[float, Field(ge=0, le=60)] = 0; camera: Id; focus: Annotated[list[Id], Field(max_length=12)]; zoom: Optional[Num] = None; azimuth: Optional[Num] = None; track: Optional[bool] = None; dof: Optional[bool] = None
class Act(M): t: T; kind: Literal['act']; who: Id; action: Id; dur: Dur = None; to: Optional[Place] = None; target: Optional[Id] = None; prop: Optional[Id] = None; hand: Hand = None; amp: Optional[Num] = None; face: Optional[Facing] = None
class Express(M): t: T; kind: Literal['express']; who: Id; expression: Id; intensity: Optional[Num] = None
class Look(M): t: T; kind: Literal['look']; who: Id; at: Place
class PlaceEv(M): t: T; kind: Literal['place']; id: Id; at: Place; facing: Optional[Facing] = None; dur: Dur = None
class Vis(M): t: T; kind: Literal['show', 'hide']; id: Id
class Attach(M): t: T; kind: Literal['attach']; prop: Id; who: Id; hand: Hand = None
class Detach(M): t: T; kind: Literal['detach']; prop: Id
class PropEv(M): t: T; kind: Literal['prop']; prop: Id; motion: Id; dur: Dur = None; to: Optional[Place] = None; amount: Optional[Num] = None; height: Optional[Num] = None; part: Optional[Id] = None; who: Optional[Id] = None
class Fx(M): t: T; kind: Literal['fx']; fx: Id; at: Place; dur: Dur = None; amount: Optional[Num] = None
class Sfx(M): t: T; kind: Literal['sfx']; sound: Id; gain: Optional[Num] = None
class Say(M): t: T; kind: Literal['say']; who: Id; text: Annotated[str, Field(max_length=160)]; lang: Optional[Literal['en', 'hi', 'gu']] = None; dur: Dur = None
Event = Annotated[Union[Act, Express, Look, PlaceEv, Vis, Attach, Detach, PropEv, Fx, Sfx, Say], Field(discriminator='kind')]
class Beat(M): t: T; name: Literal['hook', 'setup', 'escalation', 'reveal', 'punchline', 'reaction', 'callback', 'silence', 'loop']
class Format(M): aspect: Literal['9:16', '16:9', '1:1', '4:5']; fps: Literal[24, 25, 30, 60]; step: Literal[1, 2]; duration: Annotated[float, Field(ge=3, le=60)]
class Music(M): mood: Literal['sneaky', 'bouncy', 'grand', 'calm', 'tense', 'none']; from_: Optional[Num] = Field(None, alias='from'); to: Optional[Num] = None
class Meta(M): description: Optional[str] = None; hashtags: Optional[list[str]] = None; mode: Optional[Literal['deterministic', 'live', 'authored']] = None; blueprint: Optional[str] = None; provider: Optional[str] = None
class Storyboard(M):
    schemaVersion: Literal['1.1.0']; id: Annotated[str, Field(pattern=r'^[a-z0-9][a-z0-9_-]{0,80}$')]; title: Annotated[str, Field(min_length=1, max_length=400)]; premise: Annotated[str, Field(min_length=1, max_length=400)]; category: str; structure: str; audience: Literal['everyone']; format: Format; seed: int; loop: bool
    scenes: Annotated[list[Scene], Field(min_length=1, max_length=6)]; cast: Annotated[list[Cast], Field(min_length=1, max_length=5)]; props: Annotated[list[Prop], Field(max_length=48)]; shots: Annotated[list[Shot], Field(min_length=1, max_length=40)]; events: Annotated[list[Event], Field(max_length=260)]; beats: Annotated[list[Beat], Field(max_length=40)]; music: Optional[Music] = None; subtitles: Optional[bool] = None; meta: Optional[Meta] = None
    def plain(s): return s.model_dump(by_alias=True, exclude_none=True)

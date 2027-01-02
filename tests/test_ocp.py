# tests based on pyOCCT test suite
from pytest import fixture, approx

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.TopoDS import TopoDS_Shape
from OCP.collections import List_TopoDS_Shape, Array1_TopoDS_Shape

# %% TopoDS_Shape


@fixture
def boxes():

    s1 = BRepPrimAPI_MakeBox(1, 1, 1).Shape()
    s2 = BRepPrimAPI_MakeBox(1, 1, 1).Shape()
    s3 = BRepPrimAPI_MakeBox(1, 1, 1).Shape()

    return s1, s2, s3


def test_hash(boxes):

    s1, s2, s3 = boxes

    assert len({s1, s2, s3}) == 3
    assert len({s1, s1, s3}) == 2


def test_iter(boxes):

    s1, s2, s3 = boxes

    shape_list = List_TopoDS_Shape()

    assert len(shape_list) == 0

    shape_list.Append(s1)
    shape_list.Append(s2)
    shape_list.Append(s3)

    assert shape_list.Size() == 3
    assert len(shape_list) == 3

    for s in shape_list:
        assert isinstance(s, TopoDS_Shape)

    for s in list(shape_list):
        assert isinstance(s, TopoDS_Shape)


def test_shape_list_bool(boxes):

    l = List_TopoDS_Shape()

    assert not l
    assert l.IsEmpty()

    for s in boxes:
        l.Append(s)

    assert l
    assert not l.IsEmpty()


def test_shape_array(boxes):

    l = Array1_TopoDS_Shape(0, 2)

    assert l
    assert not l.IsEmpty()
    assert len(l) == 3

    for i, s in enumerate(boxes):
        l.SetValue(i, s)

    for i, s in enumerate(boxes):
        assert s.IsEqual(l(i))


# %% primitive

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.TopoDS import TopoDS_Solid, TopoDS_Shell, TopoDS_Shape


@fixture
def bldr():

    return BRepPrimAPI_MakeCylinder(1, 1)


def test_shell(bldr):

    assert isinstance(bldr.Shell(), TopoDS_Shell)


def test_solid(bldr):

    assert isinstance(bldr.Solid(), TopoDS_Solid)


def test_shape(bldr):

    assert isinstance(bldr.Shape(), TopoDS_Shape)


# %% algo

from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut, BRepAlgoAPI_Common
from OCP.TopAbs import TopAbs_ShapeEnum


@fixture
def sphere():

    return BRepPrimAPI_MakeSphere(25.4).Shape()


@fixture
def box():
    return BRepPrimAPI_MakeBox(1, 2, 3).Shape()


def test_fuse(sphere, box):

    res = BRepAlgoAPI_Fuse(box, sphere).Shape()

    assert res.ShapeType() == TopAbs_ShapeEnum.TopAbs_COMPOUND


def test_cut(sphere, box):

    res = BRepAlgoAPI_Cut(box, sphere).Shape()

    assert res.ShapeType() == TopAbs_ShapeEnum.TopAbs_COMPOUND


def test_common(sphere, box):

    res = BRepAlgoAPI_Common(box, sphere).Shape()

    assert res.ShapeType() == TopAbs_ShapeEnum.TopAbs_COMPOUND


# %% roundtrip
from OCP.BinTools import BinTools
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeSphere
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
from OCP.TopoDS import TopoDS_Shape

import io


def test_roundtrip():
    box = BRepPrimAPI_MakeBox(
        8.189314010683498, 46.85954928498498, 14.39317846913498
    ).Shape()

    sphere = BRepPrimAPI_MakeSphere(18.12601828498498).Shape()
    shape = BRepAlgoAPI_Fuse(box, sphere).Shape()

    BinTools.Write_s(shape, "shape.brep")

    with open("shape.brep", "rb") as f:
        data = f.read()

    buf = io.BytesIO(data)
    result = TopoDS_Shape()

    BinTools.Read_s(result, buf)

    assert result.ShapeType() == TopAbs_ShapeEnum.TopAbs_COMPOUND


# %% edges to wires

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from OCP.ShapeAnalysis import ShapeAnalysis_FreeBounds
from OCP.collections import HSequence_TopoDS_Shape
from OCP.gp import gp_Pnt


def test_edges2wire():

    p1 = gp_Pnt()
    p2 = gp_Pnt(1, 0, 0)
    e1 = BRepBuilderAPI_MakeEdge(p1, p2).Edge()

    p3 = gp_Pnt(1, 1, 0)
    e2 = BRepBuilderAPI_MakeEdge(p2, p3).Edge()

    seq = HSequence_TopoDS_Shape()
    seq.Append(e1)
    seq.Append(e2)

    wires = HSequence_TopoDS_Shape()

    ShapeAnalysis_FreeBounds.ConnectEdgesToWires_s(seq, 1.0e-6, False, wires)

    assert not wires.IsEmpty()
    assert wires.Length() == 1


# %% geom

from OCP.Geom import Geom_SphericalSurface
from OCP.gp import gp_Pnt, gp_Ax3, gp_Dir, gp_Sphere

import math


@fixture
def surf():

    p = gp_Pnt()
    v = gp_Dir(0, 0, 1)
    a = gp_Ax3(p, v)
    s = gp_Sphere(a, 1.0)

    return Geom_SphericalSurface(s)


def test_bounds(surf):

    u1, u2, v1, v2 = surf.Bounds()

    u1 == approx(0.0)
    u2 == approx(2.0 * math.pi)
    v1 == approx(-0.5 * math.pi)
    v2 == approx(0.5 * math.pi)


# %% attributes based on XCAFDoc_VisMaterialPBR

from OCP.XCAFDoc import XCAFDoc_VisMaterialPBR
from OCP.Quantity import Quantity_ColorRGBA


def test_attributes():

    pbr = XCAFDoc_VisMaterialPBR()

    assert isinstance(pbr.BaseColor, Quantity_ColorRGBA)
    assert isinstance(pbr.Metallic, float)

    assert pbr.Metallic == 1.0
    pbr.Metallic = 0.0
    assert pbr.Metallic == 0.0


# %% gp

from OCP.gp import gp_Vec, gp_Dir, gp_Pnt


def test_vec():

    v0 = gp_Vec()

    assert v0.Magnitude() == 0.0

    v1 = gp_Vec(1, 0, 0)

    assert v1.X() == 1.0
    assert (2 * v1).X() == 2.0
    assert (v1 / 2).X() == 0.5
    assert (v1 + v1).X() == 2.0


def test_dir():

    d0 = gp_Dir()

    assert d0.X() == 1.0
    assert d0.Y() == 0.0
    assert d0.Z() == 0.0


def test_pnt():

    p0 = gp_Pnt()

    assert p0.X() == 0.0
    assert p0.Y() == 0.0
    assert p0.Z() == 0.0

    p1 = gp_Pnt(1, 0, 0)

    assert p1.X() == 1.0
    assert p1.Y() == 0.0
    assert p1.Z() == 0.0


# %% TopLoc_Location

from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf


def test_location():

    T = gp_Trsf()
    T.SetTranslation(gp_Vec(1, 0, 0))

    loc0 = TopLoc_Location(T)

    assert (loc0 / loc0).Transformation().TranslationPart().SquareModulus() == 0.0

    loc1 = loc0 * loc0

    trans = loc1.Transformation().TranslationPart()

    assert trans.X() == 2.0
    assert trans.Y() == 0.0
    assert trans.Z() == 0.0


# %% Vis materials and handling of fields in general
from OCP.Image import Image_Texture
from OCP.Quantity import Quantity_ColorRGBA, Quantity_TOC_RGB
from OCP.TCollection import TCollection_HAsciiString
from OCP.XCAFDoc import XCAFDoc_VisMaterial, XCAFDoc_VisMaterialPBR
from OCP.collections import Vec3_float


def test_vismaterialpbr():

    name = "Dummy"
    rgba = (0.0, 0.0, 0.0, 1.0)
    metallic = 0.0
    roughness = 0.5
    emissive_strength = 5.0
    emissive_factor = (1.0, 0.35, 0.0)
    emissive = [
        e * emissive_strength for e in emissive_factor
    ]  # strength not supported in occt

    pbr = XCAFDoc_VisMaterialPBR()

    pbr.BaseColor = Quantity_ColorRGBA(*rgba)
    pbr.Metallic = metallic
    pbr.Roughness = roughness
    pbr.EmissiveFactor = Vec3_float(*emissive)
    m = XCAFDoc_VisMaterial()
    m.SetPbrMaterial(pbr)
    m.SetRawName(TCollection_HAsciiString(name))

    p = m.PbrMaterial()

    assert m.RawName().ToCString() == name
    assert (
        p.BaseColor.GetRGB().Values(Quantity_TOC_RGB) == (0.0, 0.0, 0.0)
        and p.BaseColor.Alpha() == 1.0
    )
    assert (p.Metallic, p.Roughness) == (metallic, roughness)
    assert (p.EmissiveFactor.r(), p.EmissiveFactor.g(), p.EmissiveFactor.b()) == approx(
        emissive
    )


# %% missing attribute
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDocStd import TDocStd_Document
from OCP.TDataStd import TDataStd_Name


def test_missing_attribute():

    doc = TDocStd_Document(TCollection_ExtendedString("XCAF"))
    label = doc.Main()

    # attribute does not exist
    assert not label.IsAttribute(TDataStd_Name.GetID_s())

    # this should not segfault
    label.FindAttribute(TDataStd_Name.GetID_s(), TDataStd_Name())


def test_existing_attribute():

    doc = TDocStd_Document(TCollection_ExtendedString("XCAF"))
    label = doc.Main()
    TDataStd_Name.Set_s(label, TCollection_ExtendedString("name"))

    # attribute does exist
    n = TDataStd_Name()
    assert label.FindAttribute(TDataStd_Name.GetID_s(), n)

    # check value
    assert n.Get().ToExtString() == "name"

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepGraph import (
    BRepGraph,
    BRepGraph_FaceIterator,
    BRepGraph_UID,
    BRepGraph_NodeId,
)
from OCP.TopAbs import TopAbs_ShapeEnum


def test_brepgraph():

    box = BRepPrimAPI_MakeBox(1, 2, 3).Shape()

    # construct a graph
    graph = BRepGraph()
    graph.Shapes().Add(box)

    # find the box node and reconstruct
    box_node = graph.Shapes().FindNode(box)
    box_rec = graph.Shapes().Reconstruct(box_node)
    box_shape = graph.Shapes().Shape(box_node)

    # Shape() returns the original shape
    assert box_shape.IsSame(box)

    # reconstructed shape is not the same as the original shape
    assert not box.IsSame(box_rec)

    # iterate over all faces
    f_defs = list(BRepGraph_FaceIterator(graph))

    # sanity checks
    assert len(f_defs) == 6

    for f_def in f_defs:
        uid = BRepGraph_UID(BRepGraph_NodeId.Kind_e.Face, f_def.UID)
        f = graph.Shapes().Shape(graph.UIDs().NodeIdFrom(uid))
        assert f.ShapeType() == TopAbs_ShapeEnum.TopAbs_FACE

    # iterate via CurrentID
    it = BRepGraph_FaceIterator(graph)

    while it.More():
        f = graph.Shapes().Shape(graph.UIDs().NodeIdFrom(uid))
        assert f.ShapeType() == TopAbs_ShapeEnum.TopAbs_FACE
        it.Next()

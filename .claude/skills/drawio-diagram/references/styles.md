# mxGraph style strings

Copy-paste these. Line break inside a `value` is the entity `&#10;`. Escape `&` as `&amp;`, `<` as `&lt;`.

## Vertices

```xml
<!-- standard box (blue) -->
<mxCell id="svc" value="FastAPI&#10;backend/api" style="rounded=0;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;" vertex="1" parent="1">
  <mxGeometry x="240" y="120" width="160" height="60" as="geometry"/>
</mxCell>

<!-- rounded box (process / graph node, green) -->
style="rounded=1;whiteSpace=wrap;html=1;arcSize=20;fillColor=#d5e8d4;strokeColor=#82b366;"

<!-- datastore (cylinder) -->
style="shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;backgroundOutline=1;size=15;fillColor=#ffe6cc;strokeColor=#d79b00;"

<!-- decision (diamond) -->
style="rhombus;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;"   <!-- 120x80 -->

<!-- external system (dashed, grey) -->
style="rounded=0;whiteSpace=wrap;html=1;dashed=1;fillColor=#f5f5f5;strokeColor=#666666;fontColor=#333333;"

<!-- note -->
style="shape=note;whiteSpace=wrap;html=1;size=14;fillColor=#ffffcc;strokeColor=#d6b656;align=left;verticalAlign=top;"

<!-- start / end terminator -->
style="ellipse;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;"   <!-- 80x40 -->
```

Palette in use: blue `#dae8fc`/`#6c8ebf` (services) · green `#d5e8d4`/`#82b366` (graph nodes) · orange `#ffe6cc`/`#d79b00` (stores) · yellow `#fff2cc`/`#d6b656` (decisions) · grey `#f5f5f5`/`#666666` (external).

## Edges

**Pin the connection points.** Floating connections re-route unpredictably when the file is reopened.

```xml
<mxCell id="e1" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;jumpStyle=arc;exitX=1;exitY=0.5;exitDx=0;exitDy=0;entryX=0;entryY=0.5;entryDx=0;entryDy=0;" edge="1" parent="1" source="svc" target="ddb">
  <mxGeometry relative="1" as="geometry"/>
</mxCell>
```

- Exit/entry anchors: right `exitX=1;exitY=0.5` · left `exitX=0;exitY=0.5` · top `exitX=0.5;exitY=0` · bottom `exitX=0.5;exitY=1`. Same four for `entryX`/`entryY`.
- Dashed (async / optional): add `dashed=1;`
- No arrowhead: `endArrow=none;`
- Bidirectional: `startArrow=classic;startFill=1;`
- Waypoints:

```xml
<mxGeometry relative="1" as="geometry">
  <Array as="points"><mxPoint x="520" y="300"/></Array>
</mxGeometry>
```

- Label on the edge: put it in `value` on the edge cell. To offset it, use a child label cell:

```xml
<mxCell id="e1-lbl" value="tool call" style="edgeLabel;html=1;align=center;verticalAlign=middle;" vertex="1" connectable="0" parent="e1">
  <mxGeometry x="-0.2" relative="1" as="geometry"><mxPoint as="offset"/></mxGeometry>
</mxCell>
```

## Containers and swimlanes

Children of a container use **container-relative** x/y.

```xml
<!-- grouping frame (VPC, subnet, module boundary) -->
<mxCell id="vpc" value="VPC" style="rounded=0;whiteSpace=wrap;html=1;container=1;collapsible=0;verticalAlign=top;align=left;spacingLeft=8;fontStyle=2;fillColor=none;strokeColor=#666666;dashed=1;" vertex="1" parent="1">
  <mxGeometry x="80" y="80" width="880" height="420" as="geometry"/>
</mxCell>
<mxCell id="ecs-app" value="ECS app task" style="rounded=0;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;" vertex="1" parent="vpc">
  <mxGeometry x="40" y="60" width="160" height="60" as="geometry"/>   <!-- relative to vpc -->
</mxCell>

<!-- horizontal lane stack (layer diagram) -->
style="swimlane;horizontal=0;startSize=30;html=1;whiteSpace=wrap;fillColor=none;"

<!-- vertical lanes (actor columns) -->
style="swimlane;horizontal=1;startSize=30;html=1;whiteSpace=wrap;fillColor=none;"
```

## AWS4 icon library

**One vendor library among several** — draw.io also ships `mxgraph.azure2`, `mxgraph.gcp2`, and `mxgraph.kubernetes`, which follow the same `shape=…resourceIcon;resIcon=…` pattern with their own icon names. Use the one matching the project's cloud, or stay with the plain vertex styles above if the diagram is vendor-agnostic. The AWS4 set is spelled out here because it is the one with the most fiddly attributes.

Pattern:

```xml
style="sketch=0;points=[[0,0,0],[0.25,0,0],[0.5,0,0],[0.75,0,0],[1,0,0],[0,1,0],[0.25,1,0],[0.5,1,0],[0.75,1,0],[1,1,0],[0,0.25,0],[0,0.5,0],[0,0.75,0],[1,0.25,0],[1,0.5,0],[1,0.75,0]];outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor=#ED7100;strokeColor=none;dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;whiteSpace=wrap;shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.elastic_container_service;"
```

Width/height 78×78, label below the icon. Swap `resIcon` for:

`elastic_container_service` · `fargate` · `dynamodb` · `elasticache` · `application_load_balancer` · `waf` · `bedrock` · `elastic_container_registry` · `cloudwatch_2` · `elastic_file_system` · `identity_and_access_management` · `secrets_manager` · `cloud_map`

Service-colour `fillColor`: compute `#ED7100` · database `#C925D1` · networking `#8C4FFF` · security `#DD344C` · management `#E7157B` · ML `#01A88D`.

Group frames:

```xml
style="sketch=0;outlineConnect=0;gradientColor=none;html=1;whiteSpace=wrap;fillColor=none;dashed=1;verticalAlign=top;align=left;spacingLeft=30;fontColor=#8C4FFF;strokeColor=#8C4FFF;shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_vpc;"
```

`grIcon` options: `group_vpc` · `group_aws_cloud_alt` · `group_security_group` · `group_auto_scaling_group` · `group_region`. Subnet frames use `group_vpc_subnet_private`/`_public` with `strokeColor=#00A4A6` (private) or `#7AA116` (public).

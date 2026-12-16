# 《风过青湾》M2｜给 GPT agent 的素材生成提示词

用途：补 `v002` 目前缺的"手绘感"素材。每条提示词可单独复制；先把「公共约束」贴在最前面，再贴某一条。提示词用英文写，是因为出图模型对英文的尺寸、排版约束更听话。

**出图后放到新目录** `美术参考/M2河弯_素材包_GPT/`，不要覆盖 `M2河弯_美术素材包/`。参考原图带水印和人物，不要把它们作为附件喂给出图模型；需要附图时只附本项目自己的渲染图。

## 优先级

| 序 | 素材 | 解决什么 | 文件名 |
|---|---|---|---|
| 1 | 目标图（在现有渲染上重画） | 给后续 agent 一个明确的画风终点；只当对照，不进场景 | `TARGET_BankDetail.png` 等 3 张 |
| 2 | 树冠叶簇卡 | 树冠从下面看是一团暗块，缺亮叶层和透天孔 | `CARD_LeafCluster_A/B/C.png` |
| 3 | 草簇卡 | 中景草是规则的小竖道，缺成团的草 | `CARD_GrassTuft_A/B.png` |
| 4 | 花 | 只有一种白花，粉色是悬空的菱形片 | `CARD_Flowers.png` |
| 5 | 草坡地面笔触 | 远坡是程序波纹，像沙丘 | `TEX_Ground_Meadow.png` |
| 6 | 云 | 云是带棱面的光滑球团 | `CARD_Clouds_A/B.png` |
| 7 | 树皮、石面、苔 | 现有脚本贴图对比弱、偏素 | `TEX_Bark.png` `TEX_Rock.png` `CARD_Moss.png` |
| 8 | 山体岩面 | 双峰是均匀的竖条纹 | `TEX_Cliff.png` |

1–4 收益最大；5、8 要改 M1 的地表和山体材质，先确认再做。

## 公共约束（每条前面都贴）

```text
STYLE — applies to everything below:
Hand-painted background art for a 1980s–90s cel-animated feature film, opaque poster colour / gouache on paper.
Flat tonal shapes built from visible, confident brush strokes; 3–4 values per object; a mix of crisp and soft edges.
Colours are clean and slightly warm in light, cool blue-green in shade. Shadows are coloured, never grey or black.
NOT wanted: photorealism, 3D-render look, airbrushed gradients, ink outlines, cel-shaded hard bands, pixel art,
vector flatness, lens blur, film grain, paper border, text, watermark, signature, people, animals, buildings.

OUTPUT RULES:
- PNG, sRGB, largest size the model supports (square ≥ 1024×1024, landscape 1536×1024, portrait 1024×1536).
- For cut-out sheets: fully transparent background. If transparency is impossible, use a flat pure magenta
  #FF00FF background with clean hard edges and no magenta tint on the subject.
- For sheets with several items: strict even grid, one item per cell, centred, at least 6% empty margin
  inside each cell, nothing crossing cell borders, no labels, no grid lines.
- No cast shadows on the background. No ground plane unless asked.
- Use the hex colours given as the main palette; small deviations are fine, new hues are not.
```

## 1. 目标图（附上 `场景/风过青湾/预览/M2_交付/02_成图/改后_BankDetail.png`）

同样的做法再对 `改后_BankReverse.png` 和 `改后_TexStone.png` 各出一张。

```text
Repaint the attached 3D render as a finished hand-painted background in the STYLE above. Landscape 1536×1024.
Keep exactly: camera angle, horizon, the river's course and width, both bank lines, the twin snow peaks and
waterfall, the hill outlines, the position of the tree on the left, the boulder and the white flowers.
Do not add people, animals, houses, paths, fences or boats. Do not add new landforms.

Improve only how things are painted:
- Tree canopy: dark blue-green mass (#2F3F29, #3E5036, #4F6345) with clusters of sunlit yellow-green leaves
  on top and on the outer edge (#688960, #BBCE78), a few small holes showing sky, separate leaf tips on the outline.
- Trunk and branches: olive grey in shade (#5D6A50, #71857F), warm cream where sun hits (#B6A773, #E5C993),
  dappled light patches, strokes following the wood.
- Near grass: clumps with dark bases and light tips, broad bending blades in the foreground, strokes leaning
  to the right as if in wind. Values: #2F6B2E, #4F9A2C, #86C23A, edge lights #B5CC52.
- Far slopes: broad soft patches of slightly different greens (#3A902B, #5FA326, #74AF30, #76B44A),
  only 8–14 lightness steps apart, short dabs instead of regular ripples.
- Water: keep it a clear open blue channel (#58A9CE), add soft reflections of the banks and sky near the edges,
  a dark green band under the near bank (#4C6845), a few short horizontal light streaks (#ADC9C7).
- Stones: rounded, half sunk in the bank, cream top (#E7D9BB), tan side (#BBAC80), blue-grey shade (#5B6E62),
  dark wet line where they meet soil or water, a little moss.
- Sky and cloud: saturated blue, one painted cumulus with warm white top and cool grey-blue underside.
- Mountains: blue-grey rock planes with lighter sunlit faces, slightly hazy, snow on the summits.
```

## 2. 树冠叶簇卡（三张，各 2×2 四个）

```text
Cut-out sprite sheet, square, 2×2 grid, transparent background. Four different clusters of broad deciduous
leaves, each a rounded irregular bunch of about 25–40 leaves seen from the side at eye level, as used to build
a tree canopy from overlapping cards. Each cluster fills about 80% of its cell.
Lighting is baked from directly above only: top third sunlit yellow-green (#BBCE78, #A3D052), middle mid-green
(#688960, #427642), underside and inner gaps dark blue-green (#2F3F29, #2C4B3B). No side light, no rim light.
Outline: individual leaf tips stick out all around; 2–3 small see-through gaps inside each cluster.
Each leaf is one or two brush strokes, no veins, no outlines. No branches, no trunk.
```

第二张把第三行改成：`Mostly shaded interior clusters: 80% dark blue-green (#2F3F29, #3E5036, #4F6345), only a few mid-green leaves on top, denser, fewer gaps.`

第三张改成：`Sparse twig-end sprays: a thin olive-grey twig (#71857F) with 6–12 leaves, lots of empty space between leaves, for the outer silhouette of the tree.`

## 3. 草簇卡（两张）

```text
Cut-out sprite sheet, landscape, 4 columns × 2 rows, transparent background. Eight different grass clumps seen
from the side at ground level. Every clump grows from the bottom centre of its cell and is cut flat at the
bottom edge (ground line); no soil, no ground, no shadow.
Row 1: four short dense meadow tufts, 15–25 blades each, tips leaning to the right.
Row 2: two tall clumps of broad bending blades with drooping tips; two sedge clumps with thin upright stems
and small brown seed heads (#6E5230, #A8824A).
Blade colour runs from dark base (#2F6B2E, #27563A) through mid (#4F9A2C) to light tips (#86C23A),
with a few sunlit edges (#B5CC52). Each blade is a single tapered brush stroke. No outlines.
```

第二张把行内容改成：`Row 1: four low, wide, dark-based clumps for middle distance, simplified into 5–8 big strokes each. Row 2: four soft rounded tussocks, light on top, dark underneath, no single blades readable.`

## 4. 花

```text
Cut-out sprite sheet, square, 4×4 grid, transparent background. Small wild meadow flowers, flower heads only
with at most 1 cm of stem, simple shapes of 3–6 brush strokes each, no outlines.
Row 1: white five-petal flower with orange-yellow centre — front view, three-quarter view, side view, closed bud.
  White #F6F2E4, petal shade #CDD6D2, centre #EFB23C.
Row 2: pink clover-like ball flower — front, three-quarter, side, bud. Pink #D9607A, shade #B04A66.
Row 3: warm yellow cup flower — front, three-quarter, side, bud. Yellow #F2C84A, shade #C99A2E.
Row 4: small pale blue star flower — front, three-quarter, a cluster of three, bud. Blue #8FB4E0, shade #5F86BE.
Even soft light from above, no cast shadows.
```

## 5. 草坡地面笔触（可平铺）

```text
Seamless tileable texture, square, top-down orthographic view of a sunlit meadow slope painted in the STYLE
above. The whole image is covered edge to edge by overlapping short brush dabs, all leaning the same way
toward the upper right, like grass combed by wind. Broad soft patches of slightly different greens:
#3A902B, #5FA326, #58AA3E, #74AF30, #76B44A. Lightness differences stay small (no dark holes, no highlights).
No single blades in sharp detail, no flowers, no stones, no soil, no shadows, no lighting gradient,
no vignette, no focal point. Left edge must continue into right edge and top into bottom without a seam.
```

出图模型通常做不到真正无缝，接缝和明暗不匀由导入脚本处理，不必为此反复重出。

## 6. 云（两张，各 2×2）

```text
Cut-out sprite sheet, landscape, 2×2 grid, transparent background. Four different summer cumulus clouds
painted in the STYLE above, each wider than tall with a flat-ish base and billowing top.
Light from above and slightly from the left: tops warm white (#FFFFFF, #F7F3E8), middle cream (#E8E4D6),
undersides cool blue-grey (#A9BDD0, #8FA8C2). Edges: crisp on the sunlit top, soft and broken on the base.
Semi-transparent wisps at the edges are welcome. No sky colour behind the clouds.
```

## 7. 树皮、石面、苔

```text
Seamless tileable texture, portrait 1024×1536, tree bark painted in the STYLE above, flat even light with no
shading from the trunk's roundness. Long vertical brush strokes of different widths following the grain.
Base olive grey-beige (#C3B596), strokes of cooler grey-green (#9FA58C) and warmer cream (#D8C9A0),
a few thin dark cracks (#6A6A50). No knots as focal points, no moss, no highlights, no shadows.
Left edge continues into right edge, top into bottom.
```

```text
Seamless tileable texture, square, river boulder surface painted in the STYLE above, flat even light.
Large soft planes of warm cream-grey (#D2C8B0), cooler grey patches (#B9B7A6), a few short dark chips and
hairline cracks (#8C8672), slight horizontal bias to the strokes. No moss, no highlights, no shadows,
no pebbles, no focal point. Seamless on all four edges.
```

```text
Cut-out sprite sheet, square, 2×2 grid, transparent background. Four irregular moss patches seen from above,
soft ragged edges that fade out, dabbed short strokes, greens #5E7F3C, #7FA048, #46612F. No rock underneath.
```

## 8. 山体岩面（可平铺）

```text
Seamless tileable texture, square, alpine cliff face painted in the STYLE above, flat even light.
Angular rock planes described by broad diagonal and vertical strokes: blue-grey #656E7F, mid grey #7C828B,
light warm grey #A4A59D, a few dark crevice strokes #4B5362. Irregular plane sizes, no regular stripes.
No snow, no grass, no sky, no highlights, no shadows. Seamless on all four edges.
```

## 收图时怎么看（不合格就重出）

- 背景干净：透明，或纯 `#FF00FF`，物体边缘没有白边和品红边。
- 没有描边、文字、水印、人物；没有烘进去的投影。
- 多格图：每格一个、不越格、大小相近。
- 叶簇和草簇：只有顶光（上亮下暗），没有左右方向的光。卡片在场景里会朝各个方向摆，侧光会穿帮。
- 颜色大体落在给定色值上；偏灰、偏黄绿荧光的不要。

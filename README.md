# hist-city-3d (0.1.0)

**hist-city-3d** 是一个纯 Python 的历史城郭程序化三维生成库（MIT 许可证），用于将配准后的古城图/地籍图矢量基底与方志高度/形制线索转化为带不确定性语义属性的 LOD1–LOD2 三维网格，并在外部生态库可用时采纳式对接 `cityjson`/`cjio`（CityJSON 2.0）与 `py3dtiles`（OGC 3D Tiles）。

## 三步流程

1. **建筑基底清洗**（`footprints.py`）：仅接受矢量 GeoJSON 多边形 FeatureCollection（**不做图像矢量化**）；丢弃无效/自交/空几何、面积低于阈值（默认 `4.0 m²`）的碎片以及重叠多边形中面积较小者，并输出完整丢弃原因报告。
2. **高度推断与程序化生成**（`procedural.py` + `uncertainty.py`）：按严格优先级 `gazetteer`（方志明确高度）> `typology`（形制线索映射）> `default`（基底面积分档默认区间）推断高度；纯 NumPy 生成 LOD1 平顶拉伸体与 LOD2 坡顶（庑殿/歇山/悬山/硬山 + 平顶 fallback）三角网格。
3. **开放标准导出与中间 JSON 落盘**（`cityjson_export.py`、`tiles_export.py`）：当 `cityjson`/`cjio` 或 `py3dtiles` 可用时执行导出；不可用时不编造导出结果，而是支持将包含顶点、面片与完整不确定性语义属性的中间 JSON 落盘供线下导出。

## 不确定性语义属性说明

每个生成的三维建筑实体必须完整携带以下语义属性，下游导出与中间 JSON 落盘均原样保留、不得丢弃：

- `height_min` / `height_max`：高度区间（米）
- `height_confidence`：高度置信度（0.0–1.0）
- `height_source`：高度来源（`gazetteer` / `typology` / `default` 三档之一）
- `evidence_refs`：史料指针列表（合成样例统一为 `synthetic:<id>`）
- `roof_type_confidence`：屋顶形制置信度（0.0–1.0）

## 合成数据与形制映射声明

- `fixtures/` 与 `examples/demo_city.py` 中的所有多边形基底与方志条目**均为合成示例数据**（`source="synthetic"`），不代表任何真实古城图或真实方志文献。
- `procedural.py` 内置的形制高度映射表**仅为合成示例，非建筑史或历史地理考据结论**。
- 本库仅采纳式调用 `cityjson`/`cjio`、`py3dtiles` 等外部生态，**未 fork 任何外部仓库**。

## 运行演示

```bash
PYTHONPATH=src python3 examples/demo_city.py
```

## 许可证

MIT License — 详见 `LICENSE`。

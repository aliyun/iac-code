# 选择 HDR 站点配对拓扑与配对类型

返回 [混合云容灾 HDR 产品入口](knowledge://clouds/aliyun/products/hdr/hdr.md)。本页处理 `ALIYUN::HDR::SitePair` 在主备两侧地域与 VPC 已确定之后的拓扑选型：先判定跨可用区还是非跨可用区容灾，再决定 `SitePairType` 取值与两侧可用区字段的填或省略。必需字段清单、参数绑定与输出写法见[创建专题](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)。

## 何时采用

- 调用方已给出主备地域与 VPC，仍需决定跨可用区还是非跨可用区（如跨地域云到云）配对。
- 模板需要写入或核对可选字段 `SitePairType`、`PrimarySiteZoneId`、`SecondarySiteZoneId`。
- 调用方只给了可用区或只给了地域，拓扑意图不明确，需要先澄清再写模板。
- 创建结果与预期拓扑不符，需要回查当初是否先确认了配对类型。
- 不必展开本页决策：调用方给定的字段清单不含 `SitePairType`、`PrimarySiteZoneId`、`SecondarySiteZoneId`，且需求未涉及可用区或跨可用区意图时，按入口结论只写必填字段即可，不追问拓扑也不补默认值。

## 决策顺序：先拓扑，再配对类型，最后可用区字段

可用区条件是拓扑决策的结果，不是孤立的字段校验；跳过拓扑判定直接填可用区是本页要防的主要误用。官方属性表为 `SitePairType` 列出取值 `cloud2cloud`、`zone2zone`，且 `PrimarySiteZoneId` / `SecondarySiteZoneId` 仅在站点对类型为跨可用区容灾时有效（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)）。

1. **先判定容灾拓扑**：主备是跨可用区容灾（两侧分别落在指定可用区），还是非跨可用区的云到云配对。`PrimarySiteRegionId` / `SecondarySiteRegionId` 只表达地域，不能替代可用区意图；两侧地域相同或不同都不能反推配对类型。
2. **再选择配对类型**：按下方核对表取值；拓扑明确时把配对类型显式写入 `SitePairType`，不依赖省略后的默认行为。
3. **最后决定可用区字段**：`PrimarySiteZoneId` / `SecondarySiteZoneId` 按拓扑成对填写或整体省略。

### 条件核对表

| 容灾拓扑 | `SitePairType` | `PrimarySiteZoneId` / `SecondarySiteZoneId` |
| --- | --- | --- |
| 跨可用区容灾 | `zone2zone` | 两侧成对填写，各指向对应站点的目标可用区；缺一侧即不完整 |
| 非跨可用区（云到云，如跨地域容灾） | `cloud2cloud` | 两个字段都省略，不为「完整性」补值 |
| 拓扑或配对类型未明确 | 先澄清，不臆断 | 澄清前标为待定，不凭猜测填写或省略 |

给定场景后，按表逐项列出应填字段、应省略字段与需澄清项，再落到模板。8 个必填字段两侧成对提供，不受拓扑决策影响；两侧可用区 ID 未给出时向调用方索取，不猜测。

## 未明确时的澄清规则

- 需澄清项是「是否跨可用区容灾」，等价于确认 `SitePairType` 应选 `zone2zone` 还是 `cloud2cloud`。澄清前只整理 8 个必填字段，把 `SitePairType` 与两侧可用区标为待定；不要把「省略三个可选字段」写成已确认的非跨可用区方案，也不推断省略 `SitePairType` 后的默认行为（官方摘录未给出默认值，不臆断补救）。
- 调用方已明确限定只用必填字段或给定字段清单时，按其清单省略未列出的可选字段，无需追问，也不为「完整性」补值；这表示字段范围已指定，不表示已确认配对类型或默认拓扑。若清单与业务拓扑冲突（如需求要跨可用区却未列可用区字段），先澄清冲突，不自行补字段。
- 只给可用区 ID 不等于已确认配对类型：先确认是跨可用区容灾并选 `zone2zone`，再成对写入两侧可用区。
- 复制技术选型（云盘异步复制 / CDR）不是 `SitePairType` 的取值来源，选型见[能力专题](knowledge://clouds/aliyun/products/hdr/capabilities.md)；站点自身类型 `PrimarySiteType` / `SecondarySiteType` 也不是配对类型，区分见创建专题「易错边界」。

官方摘录对两个取值的描述未展开语义，上述对应按取值命名与可用区字段的有效条件核对；完整语义以官方资源定义为准，目标版本 schema 另有说明时以其为准，存疑时按[核实专题](knowledge://clouds/aliyun/products/hdr/verify-fields.md)查询。

## 易错边界与可核对后果

- 只填可用区、未确认配对类型：可用区字段的有效性取决于配对类型，缺少类型确认就不能保证建立跨可用区配对，预期拓扑可能未被表达；这是模板层面即可核对的缺口，不必等云端报错。
- 非跨可用区配对中误填可用区：与官方「仅跨可用区类型有效」约束冲突，模板层面即可判定误填，应删除而不是留作「备用」；云端是报错还是忽略未核实，不预设结果。
- 跨可用区场景只填一侧可用区：两侧可用区须成对，缺侧即不完整，补齐另一侧而不是删掉已填侧。
- 把地域 ID 当作可用区 ID 填入：`RegionId` 与 `ZoneId` 粒度不同，属取值/依赖错误，应改用对应站点的真实可用区 ID，而不是用地域 ID 冒充。
- 误配的修正代价：全部 11 个属性「允许更新」均为否，拓扑误配不能靠更新原地修正，须新建站点对并同步切换 `SitePairId` 等下游 ID 引用，处置顺序见[排查专题](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。

## 来源

- [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)
- [混合云容灾服务产品概览](https://help.aliyun.com/zh/hdr/product-overview/what-is-hybrid-disaster-recovery)

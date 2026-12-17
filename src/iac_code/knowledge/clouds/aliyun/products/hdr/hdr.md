# 混合云容灾 HDR（Hybrid Disaster Recovery）

混合云容灾 HDR 为本地数据中心与阿里云上的企业关键业务提供本地备份与云上容灾一体化服务，可配合灾备一体机保障数据安全与业务连续性，RPO 低至秒级、RTO 分钟级（[混合云容灾服务](https://help.aliyun.com/zh/hdr/)、[产品概览](https://help.aliyun.com/zh/hdr/product-overview/what-is-hybrid-disaster-recovery)）。本入口适用于生成或修改包含 `ALIYUN::HDR::SitePair` 的阿里云 ROS 模板；当前仅核实该资源，其他 HDR 资源需逐项查询官方定义。

## 核心选型

- 在模板中建立主站点与备站点的容灾配对用 `ALIYUN::HDR::SitePair`：只资源化站点配对，不创建 VPC（VPC 由调用方提供或同栈另行创建），也不编排复制策略、沙箱演练、故障转移或故障恢复。
- 配对拓扑：先判定是否跨可用区容灾，再定 `SitePairType` 与两侧可用区字段——跨可用区用 `zone2zone` 并成对填写两侧可用区，非跨可用区用 `cloud2cloud` 并省略两个可用区字段；拓扑或配对类型未明确先澄清，不臆断省略配对类型后的默认行为。条件核对表、澄清规则与误填后果见[配对拓扑选型](knowledge://clouds/aliyun/products/hdr/choose-site-pair-topology.md)。
- 复制技术（云盘异步复制 / 连续复制 CDR）是容灾方案规划决策，不映射为 SitePair 属性；仅编写 SitePair 模板时无需阅读 [HDR 能力与容灾技术选型](knowledge://clouds/aliyun/products/hdr/capabilities.md)，规划容灾方案时再查。

## 常用判断

下列结论已按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)核实，常规创建与自查仅用本页即可完成，直接采用，不要为复核字段名、必填划分、类型、输出或可更新性发起文档搜索、API 元数据查询或读取核实专题。细节按需读专题：配对拓扑与可用区条件读[配对拓扑选型](knowledge://clouds/aliyun/products/hdr/choose-site-pair-topology.md)；字段清单、命名与字段最小化、VPC 复用与输出写法读[创建专题](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)；变更与失败处置读[排查专题](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)；仅摘录未覆盖的约束按[核实专题](knowledge://clouds/aliyun/products/hdr/verify-fields.md)查官方定义。

- 创建：主/备两侧的名称、地域、类型与 VPC 成对必填；全部 11 个属性均为 String，参数一律按 String 声明，不按名称猜 Number/Json。
- 绑定：逻辑 ID 用调用方指代该资源的名称（业务名等间接指代也算指定，不用类型短名替代）；未指定的参数名按逻辑 ID 拼接属性原名派生，每个属性 `Ref` 绑定自己的参数，不挪用业务开关或其他资源输入；参数定义只保留调用方明确要求的字段。
- 输出与条件：`Fn::GetAtt` 可取 `SitePairId`、`PrimarySiteId`、`SecondarySiteId`，第一个操作数是已声明资源而非输入参数；资源与其输出按同一业务开关启用时复用同一个已有条件，不挂在语义相反的条件上。
- 变更：任何输入改动都不能按原地更新处理，应新建站点对并同步切换下游 ID 引用；处置顺序与未核实的替换行为见排查专题。
- 失败：先区分创建期还是更新期失败，修正模板或改走新建替代路径后再提交，不原样重试；分类核对见排查专题。

## 相关入口

调用方已逐项给出参数命名、类型与字段要求时以其要求为准，下列通用规范页不提供必需信息，无需读取；仅在需要补充调用方未指定的细节时查阅。

- [产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

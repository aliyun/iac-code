# 混合云容灾 HDR（Hybrid Disaster Recovery）

混合云容灾 HDR 为企业应用提供云上和本地双备份与云容灾，可配合灾备一体机保障数据安全与业务连续性；它面向本地数据中心与阿里云之间的一体化容灾场景（[混合云容灾服务](https://help.aliyun.com/zh/hdr/)、[产品概览](https://help.aliyun.com/zh/hdr/product-overview/what-is-hybrid-disaster-recovery)）。本入口适用于生成或修改包含 `ALIYUN::HDR::SitePair` 的阿里云 ROS 模板；当前仅核实该资源，其他 HDR 资源需逐项查询官方定义。

## 核心选型

- 先按业务规模、操作系统、云盘类型、是否需要沙箱演练以及可接受的 RPO/RTO 选择复制技术；技术差异与适用边界见 [HDR 能力与容灾技术选型](knowledge://clouds/aliyun/products/hdr/capabilities.md)。
- 需要在模板中建立主站点与备站点的容灾关系时，使用 `ALIYUN::HDR::SitePair`。它只资源化站点配对，不创建 VPC，也不编排复制策略、沙箱演练、故障转移或故障恢复。
- 首次创建的输入字段、VPC 依赖（复用已有或同栈创建）、参数绑定与输出写法见 [创建与核对 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)。
- 站点对已创建后想修改任一输入，或创建/更新失败需要归类定位时，见 [排查与变更 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。
- 已核实结论直接采用，不为复核而联网：必填与可选的划分、属性全部为 String、`SitePairType` 取值、三个输出属性，以及全部属性不允许更新；不要为确认这些结论抓取官方页面或调用元数据接口。
- 仅摘录未覆盖的约束（站点自身类型的枚举、长度与格式、更新触发替换还是报错、版本差异、其他 HDR 资源）才按 [核实 HDR 字段与官方入口](knowledge://clouds/aliyun/products/hdr/verify-fields.md) 的顺序查官方资源定义或 ROS `GetResourceType`；遇 DNS 失败、超时等临时错误改用已核实摘录继续，不原样重试同一 URL，也不据此判定资源类型不存在。

## 关键约束

- `ALIYUN::HDR::SitePair` 的 8 个必填字段成对描述两侧站点的名称、地域、类型与所属 VPC，均直接位于资源 `Properties` 下；缺任一侧都无法构成有效站点配对（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)，字段含义与依赖选择见创建专题）。
- 官方属性表对全部 11 个属性（8 个必填、`SitePairType` 与两个可用区字段）均标注允许更新为否：已建站点对的任何输入改动都不能按原地更新处理，应规划新建站点对等替代路径；变更处置、失败归类与未核实的替换行为见排查专题。
- 可用区字段仅在跨可用区容灾的配对类型下有效；站点自身类型与配对类型语义不同。配对类型 `SitePairType` 的官方取值为 `cloud2cloud`、`zone2zone`，站点自身类型的合法取值与长度、格式约束未核实，不臆造枚举，也不把常见示例当作完整校验白名单（联动判断见创建专题，未核实项见核实专题）。
- 创建成功后返回站点配对与两侧站点 ID，可供模板内其他资源或 `Outputs` 引用；合法输出目标、引用与条件启用边界见创建专题与排查专题。
- 资源逻辑 ID 用调用方明确指定的名称，不能用资源类型短名替代；逻辑 ID 取错会连带派生参数名与输出引用一起错位。为外部输入声明模板参数时，参数名、类型与字段只按调用方明确要求填写；未被要求的 `Description` 等元数据不要自行添加，命名与逐参数复核规则见创建专题。

## 导航

- [HDR 能力与容灾技术选型](knowledge://clouds/aliyun/products/hdr/capabilities.md)
- [创建与核对 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)
- [排查与变更 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)
- [核实 HDR 字段与官方入口](knowledge://clouds/aliyun/products/hdr/verify-fields.md)
- [产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 官方入口

- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)
- [产品概览](https://help.aliyun.com/zh/hdr/product-overview/what-is-hybrid-disaster-recovery)
- [`ALIYUN::HDR::SitePair` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)

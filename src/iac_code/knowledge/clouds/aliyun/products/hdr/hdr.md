# 混合云容灾 HDR（Hybrid Disaster Recovery）

混合云容灾 HDR 为企业应用提供云上和本地双备份与云容灾，可配合灾备一体机保障数据安全与业务连续性；它面向本地数据中心与阿里云之间的一体化容灾场景（[混合云容灾服务](https://help.aliyun.com/zh/hdr/)、[产品概览](https://help.aliyun.com/zh/hdr/product-overview/what-is-hybrid-disaster-recovery)）。本入口适用于生成或修改包含 `ALIYUN::HDR::SitePair` 的阿里云 ROS 模板；当前仅核实该资源，其他 HDR 资源需逐项查询官方定义。

## 核心选型

- 规划容灾方案时，先按业务规模、操作系统、云盘类型、是否需要沙箱演练以及可接受的 RPO/RTO 选择复制技术；技术差异与适用边界见 [HDR 能力与容灾技术选型](knowledge://clouds/aliyun/products/hdr/capabilities.md)。
- 需要在模板中建立主站点与备站点的容灾关系时，使用 `ALIYUN::HDR::SitePair`。它只资源化站点配对，不创建 VPC，也不编排复制策略、沙箱演练、故障转移或故障恢复。
- 站点配对的输入字段、VPC 依赖、条件输出与易错边界见 [创建与核对 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)。
- 需要核对枚举、长度、格式或版本差异时，先查官方资源定义和 ROS `GetResourceType`；查询顺序与当前未核实项见 [核实 HDR 字段与官方入口](knowledge://clouds/aliyun/products/hdr/verify-fields.md)。

## 关键约束

- `ALIYUN::HDR::SitePair` 的 8 个必填字段成对描述两侧站点的名称、地域、类型与所属 VPC，均直接位于资源 `Properties` 下；主/备两侧成对提供，缺任一侧都无法构成有效站点配对（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)）。完整字段与依赖选择见 [创建与核对 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)。
- 可用区字段仅在跨可用区容灾的配对类型下有效；站点自身类型与站点配对类型语义不同。具体判断见 [创建与核对 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)。
- 资源创建成功后返回站点配对与两侧站点 ID，可供模板内其他资源或 `Outputs` 引用；合法输出目标与引用边界见 [创建与核对 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)。
- 类型类属性的合法取值、字符串长度与格式约束未在当前官方摘录中列出；未确认前不臆造枚举，也不要把常见示例当作完整校验白名单。

## 导航

- [HDR 能力与容灾技术选型](knowledge://clouds/aliyun/products/hdr/capabilities.md)
- [创建与核对 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)
- [核实 HDR 字段与官方入口](knowledge://clouds/aliyun/products/hdr/verify-fields.md)
- [产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 官方入口

- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)
- [产品概览](https://help.aliyun.com/zh/hdr/product-overview/what-is-hybrid-disaster-recovery)
- [`ALIYUN::HDR::SitePair` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)

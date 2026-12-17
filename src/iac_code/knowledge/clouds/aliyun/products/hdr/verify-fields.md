# 核实 HDR 字段与官方入口

返回 [混合云容灾 HDR 产品入口](knowledge://clouds/aliyun/products/hdr/hdr.md)。常规创建与输出核对不必读取本页；只在需要确认摘录未覆盖的约束时按下列顺序查询。

## 查询顺序

1. 先读[产品入口](knowledge://clouds/aliyun/products/hdr/hdr.md)：常用判断已按官方定义核实，常规创建与自查直接采用，不要为复核这些结论发起联网抓取或元数据查询。字段清单与命名细节读[创建专题](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)，变更或失败读[排查专题](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。
2. 仅当需要摘录未覆盖的约束（站点自身类型的枚举、长度与格式、`SitePairType` 取值的完整语义与省略时的默认行为、更新是触发替换还是报错、版本差异、其他 HDR 资源类型）时，才查官方资源定义 <https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair>，或目标版本官方 schema 与 [ROS `GetResourceType` API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)（资源类型传 `ALIYUN::HDR::SitePair`）。元数据查询的 API action 是 `GetResourceType`，资源类型名作为其参数传入；资源类型名含冒号，不是合法 API action，直接当 action 调用会被拒绝；工具自身的参数校验报错不构成产品约束证据，应改正查询方式而不是重复提交同一调用。
3. 联网遇到 DNS 解析失败、超时，或元数据查询返回「temporarily unavailable」等临时错误时，不能据此判定文档、API 或资源类型不存在；不原样重试同一 URL，改用已核实摘录继续核对，必要时换另一官方入口或稍后重查。
4. 仍无法确认时，如实说明“未核实”，不要把缺失约束写成默认值或校验白名单。

## 证据边界

- 站点自身类型（`PrimarySiteType` / `SecondarySiteType`）在官方属性表约束列为「无」，未给出枚举。未核实项清单、处置顺序与影响评估见[排查专题「未核实边界」](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。
- 若官方文档与当前摘录冲突，以目标版本官方 schema 为准。

## 来源

- [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)
- [ROS `GetResourceType` API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)
- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)

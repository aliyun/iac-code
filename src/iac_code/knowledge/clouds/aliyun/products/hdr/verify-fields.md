# 核实 HDR 字段与官方入口

返回 [混合云容灾 HDR 产品入口](knowledge://clouds/aliyun/products/hdr/hdr.md)。

## 查询顺序

1. 先读本产品入口与创建、排查专题。必填与可选的划分、属性类型（全部 String）、`SitePairType` 取值、三个输出属性、全部属性「允许更新：否」均已核实，直接采用，不要为复核这些结论发起联网抓取或元数据查询。
2. 仅当需要摘录未覆盖的约束（站点自身类型的枚举、长度与格式、更新是触发替换还是报错、版本差异、其他 HDR 资源类型）时，才查官方资源定义 <https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair>，或目标版本官方 schema 与 [ROS `GetResourceType` API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)（资源类型传 `ALIYUN::HDR::SitePair`）。
3. 联网遇到 DNS 解析失败、超时，或元数据查询返回「temporarily unavailable」等临时错误时，不能据此判定文档、API 或资源类型不存在；不原样重试同一 URL，改用已核实摘录继续核对，必要时换另一官方入口或稍后重查。
4. 仍无法确认时，如实说明“未核实”，不要把缺失约束写成默认值或校验白名单。

## 证据边界

- `SitePairType` 的官方取值已在属性表列出：`cloud2cloud`、`zone2zone`；语义与版本差异以目标版本官方 schema 为准。
- `PrimarySiteType` / `SecondarySiteType` 的合法取值与字符串长度、格式约束未核实（属性表约束列为「无」，未给出枚举）。
- 官方属性表已明确全部 11 个属性「允许更新：否」；但修改这些属性时 ROS 触发替换还是直接报错，摘录未说明，属未核实项，处置见 [排查与变更 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/troubleshoot-site-pair.md)。
- 其他 HDR 资源类型未覆盖；涉及时以官方资源目录为准。
- 若官方文档与当前摘录冲突，以目标版本官方 schema 为准。

## 来源

- [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)
- [ROS `GetResourceType` API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)
- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)

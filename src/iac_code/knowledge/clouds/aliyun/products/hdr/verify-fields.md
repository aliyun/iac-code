# 核实 HDR 字段与官方入口

## 查询顺序

1. 先读本产品入口与已核实的官方资料，确认字段、条件与输出。
2. 涉及 `ALIYUN::HDR::SitePair` 时，查官方资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair>。
3. 需要枚举、长度、格式或版本差异时，再查目标版本官方 schema 或 [ROS `GetResourceType` API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)，资源类型传 `ALIYUN::HDR::SitePair`。
4. 仍无法确认时，如实说明“未核实”，不要把缺失约束写成默认值或校验白名单。

## 证据边界

- `SitePairType` 的完整取值未在当前官方摘录中列出。
- `PrimarySiteType` / `SecondarySiteType` 的合法取值与字符串长度、格式约束未核实。
- 其他 HDR 资源类型未覆盖；涉及时以官方资源目录为准。
- 若官方文档与当前摘录冲突，以目标版本官方 schema 为准。

## 来源

- [`ALIYUN::HDR::SitePair` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair)
- [ROS `GetResourceType` API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)
- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)

# 字段核对与官方资料查询

主参考：[弹性加速计算实例 EAIS](knowledge://clouds/aliyun/products/eais/eais.md)。本页整理核对 EAIS 字段时的资料选择与当前未覆盖点；未确认内容先查官方来源，不要凭记忆补写。

## 核对顺序

1. 先查产品入口与对应专题：已覆盖的必填项、取值与可用输出属性可直接采用。
2. 判断字段是否存在、类型、必填性、枚举或输出属性时，以官方 ROS 资源 Schema 为准：[ALIYUN::EAIS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance)、[DATASOURCE::EAIS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance)、[ALIYUN::EAIS::ClientInstanceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-clientinstanceattachment)。
3. 解释业务语义、适用场景与使用限制时，查官方产品文档；产品定位见[什么是弹性加速计算实例 EAIS](https://help.aliyun.com/zh/eais/product-overview/what-is-eais)。

## 资料取舍

- 资源结构、字段层级、必填性、枚举与输出属性以目标资源类型的官方 Schema 为准。
- 业务语义、适用场景与使用限制以产品文档为准。
- 两者不一致时，先按各自适用范围核对版本与目标类型；不要把不同来源的字段简单取并集，也不要凭 API/SDK 参数推断 ROS 属性。

## 当前需查询的点

- `InstanceType` 的完整可取值列表；
- `EnvironmentVar` 列表项结构；
- `JupyterUrl` 的返回条件；
- `RefreshOptions` 的默认值与完整语义；
- `ALIYUN::EAIS::ClientInstanceAttachment` 的其他可选属性与其他部署模式的条件必选项。

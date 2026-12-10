# 在网关下创建服务

本专题面向 ROS 资源 `ALIYUN::APIG::Service`，说明何时创建服务、如何按来源补条件字段以及输出边界。返回[云原生API网关（APIG）](knowledge://clouds/aliyun/products/apig/apig.md)；字段完整性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)为准。

## 何时采用

需要在已有云原生API网关实例下新增后端服务时使用本资源。`GatewayId` 是必填 string，指向已存在网关；本资源不创建网关实例。若目标只是读取已有服务，改用[查询已有服务](knowledge://clouds/aliyun/products/apig/service-lookup.md)，不要为查询而重复创建服务。

## 先定 SourceType，再补字段

`SourceType` 决定服务来源和配套字段。常见取值包括 `DNS`、`K8S`、`MSE_NACOS`、`FC3`、`SAE_K8S_SERVICE`、`VIP`、`AI`、`AGENT`；不同官方摘录的取值口径不完全一致，本页列表不是完整枚举或校验白名单，采用非 `DNS` 取值前先核对当前官方 schema。

- `ServiceName`：服务名。当前 GetResourceType 摘要注明 `SourceType` 为 `VIP`、`DNS` 或 `AI` 时需要手动填写。
- `GroupName`：服务分组名；`SourceType` 为 `MSE_NACOS` 时需要指定。
- `Namespace`：服务命名空间；官方资源文档注明 `SourceType` 为 `K8S` 或 `MSE_NACOS` 时需要指定。
- `AiServiceConfig`：AI 服务配置，仅 `SourceType` 为 `AI` 时适用。常见子字段为 `Provider`、`Address`、`Protocols`、`ApiKeys`、`EnableHealthCheck`；完整必填性、取值与嵌套结构以官方属性表为准。真实 `ApiKeys` 不应明文写入模板，应由调用方通过受控输入提供。
- `Addresses`：IP 或域名地址列表，最多 10 组；列表项内部结构以官方属性表为准。
- `Qualifier`：函数版本或别名；适用来源类型未在当前摘录中完整给出，需要时先查官方文档。
- `ResourceGroupId`：资源组 ID；仅在服务需要纳入资源组管理时配置。

官方顶层属性表中标注为可选的字段，命中上述来源条件时仍要补齐；不要因“可选”漏填条件字段。

## 输出与易错边界

`Fn::GetAtt` 可取：`Addresses`、`AiServiceConfig`、`GatewayId`、`GroupName`、`Namespace`、`Qualifier`、`ResourceGroupId`、`ServiceId`、`ServiceName`。

- `ServiceId` 是创建结果标识，用于 `Outputs` 或同栈数据源引用；不要写回本资源 `Properties`。
- `SourceType` 不在服务资源输出清单内；需要读取来源类型时使用数据源。
- `Addresses` 超过 10 组会违反长度约束。
- `Addresses` 列表项或 `AiServiceConfig` 子字段证据不足时，不要凭 API 或 SDK 参数推断 ROS 层级，先查官方属性表。

## 官方资料

- `ALIYUN::APIG::Service`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service
- `DATASOURCE::APIG::Service`（读取 `SourceType`）：https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service

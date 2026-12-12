# 触发器列表查询（只读数据源）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用

账号中已有旧版 FC 2.0 服务与函数、触发器不在本栈创建或修改，只需按服务名加函数名定位、可选按名称前缀筛选，并把触发器名称列表或详情用于输出与后续引用时，用 `DATASOURCE::FC::Triggers`。该类型用于获取触发器列表，只查询，不创建、修改或删除任何云资源；不要为查询顺带声明 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 或触发器管理资源（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-triggers)）。

适用前提：命名空间是 `DATASOURCE::FC`（不是 `FC3`），`ServiceName` 加 `FunctionName` 共同定位旧版 FC 2.0 体系中的函数，两个字段缺一不可；FC3 无服务层级、函数是一级实体，FC3 对象不套用本查询，面向 FC3 时另行核对对应数据源类型。与单触发器管理资源分工：本数据源只读取既有列表，需要创建、修改或删除单个触发器时用对应管理资源（FC3 见[配置事件触发器](knowledge://clouds/aliyun/products/fc3/trigger.md)，旧版 FC 2.0 见[旧版事件触发器](knowledge://clouds/aliyun/products/fc3/legacy-fc-trigger.md)），不要用数据源替代管理动作，也不要为了查询去声明触发器。与[服务列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-services.md)、[服务别名查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)的分工：Services 查账号内服务，Aliases 查指定服务下的别名，本类型查指定服务与函数下的触发器。

## 输入约束与刷新策略

四个属性均位于 `Properties` 顶层，没有包装对象；完整属性表与可运行示例见[官方类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-triggers)：

- `FunctionName`（String，必填，允许更新）：目标函数名称，通常由调用方经 `String` 参数 `Ref` 传入。
- `ServiceName`（String，必填，允许更新）：目标函数所属服务名称，同样由调用方传入；两个定位字段缺一不可，不能用其中一个替代另一个；模板中应逐项核对两项均已显式给出。
- `Prefix`（String，可选，允许更新）：名称前缀过滤，返回的触发器名称必须以 `Prefix` 开头（如 `Prefix` 为 `a`，返回名称均以 `a` 开始）；不需要过滤时省略该属性，不要主动补空字符串或默认值。
- `RefreshOptions`（String，可选，允许更新）：资源栈更新时数据源的刷新策略，允许值仅 `Never`、`Always`，默认 `Never`（更新栈时从不刷新数据源）。希望沿用已查询结果、避免栈更新引起输出变化时不写该属性，默认 `Never` 下不要假设栈更新会刷新；需要列表在栈更新时始终反映账号现状时显式写 `Always`，仅在业务明确要求时写入。

不要按 FC API 请求参数或 FC3 触发器写法添加类型页未列出的字段；两个定位字段虽标记允许更新，更新的是数据源查询目标，不表示会修改账号中的服务、函数或触发器。最短局部片段（占位符）：

```json
{
  "Type": "DATASOURCE::FC::Triggers",
  "Properties": {
    "ServiceName": {"Ref": "<服务名参数>"},
    "FunctionName": {"Ref": "<函数名参数>"}
  }
}
```

## 输出与引用

`Fn::GetAtt` 返回值：`TriggerNames`（List，触发器名称列表）、`Triggers`（List，触发器详情列表）。只需要名称时取 `TriggerNames`，如 `"Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "TriggerNames"]}`；需要触发器类型、配置或事件源等详情时取 `Triggers`。输出属性名与官方返回属性逐字一致，不要写成单数或自造名称；`Fn::GetAtt` 第一个元素必须是本数据源在 `Resources` 中声明的逻辑 ID，不要指向参数、管理资源或其他数据源。

`Triggers` 列表项字段（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-triggers)）：`TriggerName`、`TriggerId`、`TriggerConfig`（String，触发器配置）、`TriggerType`（String，触发器类型；官方类型页列出取值 `oss`、`log`、`timer`、`http`、`tablestore`、`cdn_events`、`mns_topic`，各类型触发机制查对应官方触发器概述文档）、`Description`、`InvocationRole`（事件源调用函数所需角色）、`Qualifier`（服务的版本）、`SourceArn`（触发器事件源的 ARN）、`DomainName`（域名名称）、`CreatedTime`、`LastModifiedTime`。本数据源详情里的 `TriggerConfig` 是 String，与 `ALIYUN::FC3::Trigger` 输入属性 `TriggerConfig`（Map）不是同一结构，不要当作对象直接取子字段；需要解释配置内容时查对应触发器类型的官方文档。

## 易错边界

- 必填定位字段 `ServiceName`、`FunctionName` 缺失属模板结构问题，静态核对时应逐项确认；服务与函数是否存在、读取权限、列表内容属账号侧事实，离线校验只能核对结构与引用，需由部署方在目标账号核实。
- 前缀下没有匹配触发器时返回空列表，空列表不代表模板错误；不要硬编码列表索引或假定列表非空、有序。
- 与其他旧版数据源分工：`DATASOURCE::FC::Services` 无必填定位字段，查账号内服务列表；`DATASOURCE::FC::Aliases` 必填 `ServiceName`，查单服务别名列表；本类型必须同时给出服务名与函数名，不要漏掉其一。
- 字段未覆盖或存疑时查该数据源官方类型页，或按完整类型名 `DATASOURCE::FC::Triggers` 查询资源定义，不要猜测取值或层级。

# 查询迁移作业

用 `DATASOURCE::DTS::MigrationJob` 按迁移实例 ID 只读查询迁移作业信息，可在 `Outputs` 中暴露作业属性，或为后续判断提供取值；该数据源不创建、不修改任何云端资源，也不能替代 `ALIYUN::DTS::Instance`。返回[数据传输服务 DTS 主入口](knowledge://clouds/aliyun/products/dts/dts.md)。

## 何时采用

- 已有 DTS 迁移实例，需要读取作业的规格、引擎、地域、创建时间或计费方式，而不需要新建或变更资源。
- 需要在资源栈内引用已有迁移作业的只读属性。
- 不适用于创建消费组；订阅实例的下游消费凭据使用 `ALIYUN::DTS::ConsumerGroup`。

## 依赖与接线

`DtsInstanceId` 为必填属性，直接位于 `Properties` 下，指向目标 DTS 实例。

- 同栈实例：实例由本模板创建时，用 `Fn::GetAtt` 取 `ALIYUN::DTS::Instance` 的 `InstanceId` 作为 `DtsInstanceId`，引用会建立隐式依赖，实例先创建、数据源后查询：

```json
"DtsInstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
```

- 已有实例：先声明调用方提供的实例 ID 参数，再经 `Ref` 传入 `DtsInstanceId`；此时无栈内依赖，实例存在性与运行状态由调用方确认。
- 官方页面将其描述为迁移实例 ID；跨迁移、同步实例类型使用前，先核对[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob)。

## 刷新与可用输出

- `RefreshOptions` 可选，控制栈更新时数据源的刷新策略；取值 `Always`（默认）或 `Never`。`Always` 表示每次栈更新都刷新数据源，`Never` 表示栈更新时不刷新；未填写时按官方默认 `Always` 处理。
- `Fn::GetAtt` 可取：`CreateTime`、`DestinationEndpointEngineName`、`DestinationSourceEndpointRegion`、`DtsInstanceId`、`InstanceClass`、`PaymentType`、`SourceEndpointEngineName`、`SourceEndpointRegion`。

## 容易踩的坑

- 把数据源当创建型资源使用，或期望它修改作业配置。
- 用任务 `JobId` 代替实例 ID 传入 `DtsInstanceId`。
- 输出名写成 `PayType`（正确输出为 `PaymentType`），或把 `DestinationSourceEndpointRegion` 改写成其他命名；数据源没有 `InstanceId` 输出，需要实例 ID 时取 `DtsInstanceId`。
- 使用上述清单之外的属性名（如凭印象的作业状态、作业名称类字段）前，未经 ROS `GetResourceType` 或资源定义核实。
- 需要作业运行状态时另行按 DTS 控制台或作业状态判断；本数据源输出清单未包含状态字段。

## 相关专题与来源

- [创建 DTS 实例](knowledge://clouds/aliyun/products/dts/dts-provision-instance.md)
- [管理订阅消费组](knowledge://clouds/aliyun/products/dts/dts-manage-consumer-group.md)
- [`DATASOURCE::DTS::MigrationJob` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob)

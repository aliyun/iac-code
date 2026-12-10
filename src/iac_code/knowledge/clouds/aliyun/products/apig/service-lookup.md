# 查询已有服务

本专题面向 ROS 数据源 `DATASOURCE::APIG::Service`，说明只读查询、同栈与模板外服务的引用差异以及输出边界。返回[云原生API网关（APIG）](knowledge://clouds/aliyun/products/apig/apig.md)；字段完整性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)为准。

## 何时采用

- 查询一个已有 APIG 服务的详情，并把结果用于 `Outputs` 或下游引用；本数据源不创建、不变更服务。
- 查询本栈新建服务时，先用 `ALIYUN::APIG::Service` 创建，再读取其输出；创建条件见[在网关下创建服务](knowledge://clouds/aliyun/products/apig/service-creation.md)。
- 查询模板外已有服务时，由调用方提供服务 ID；不要为了查询而重复创建服务。

## 依赖与引用

`ServiceId` 是必填 string，按服务来源选择写法：

- **同栈服务**：用 `Fn::GetAtt` 引用服务资源的 `ServiceId` 输出。引用表达式本身建立隐式依赖，ROS 先创建服务、后执行查询；需要显式表达顺序时，可在数据源上声明指向服务资源的 `DependsOn`。
- **模板外服务**：用 `Ref` 引用已声明的 String 参数，由调用方提供实际服务 ID。

同栈引用的最短局部片段（占位符必须替换为实际资源逻辑 ID）：

```json
"ServiceId": { "Fn::GetAtt": ["<服务资源逻辑ID>", "ServiceId"] }
```

## 更新策略

`RefreshOptions` 仅属于数据源，控制资源栈更新时的刷新策略。常见取值为 `Always`、`Never`；`Never` 表示更新时不刷新该数据源，`Always` 的完整语义和默认值以官方资源文档为准。未明确要求改变刷新行为时，不要主动添加该字段。

## 输出与易错差异

`Fn::GetAtt` 可取：`Addresses`、`AiServiceConfig`、`GatewayId`、`GroupName`、`Namespace`、`Qualifier`、`ResourceGroupId`、`ServiceId`、`ServiceName`、`SourceType`。

- `SourceType` 是数据源输出，但不是服务资源输出；需要读取来源类型时选择本数据源。
- `ServiceId` 在数据源侧是必填输入；不要与创建资源的输出属性混用。
- 数据源不能替代创建动作；模板外服务的存在性与访问权限由调用方确认。

## 官方资料

- `DATASOURCE::APIG::Service`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service
- `ALIYUN::APIG::Service`（同栈创建来源）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service

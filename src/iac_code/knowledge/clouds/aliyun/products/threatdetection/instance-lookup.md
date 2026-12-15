# 查询与复用已有实例

返回[云安全中心产品入口](knowledge://clouds/aliyun/products/threatdetection/threatdetection.md)。需要新购或变配实例时见[购买与续费云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-purchase.md)。约束依据[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-threatdetection-instances)。

## 何时采用

栈内只需引用已有云安全中心实例的基础信息（输出实例 ID、供其他资源属性引用）时使用 `DATASOURCE::ThreatDetection::Instances`；它只读查询，不创建实例、不产生购买费用。需要新购或变配时改用 Instance 资源；若要把既有实例配置迁入栈或更新已管理实例，先见[迁移与更新既有云安全中心实例](knowledge://clouds/aliyun/products/threatdetection/instance-migration.md)。

## 过滤与刷新策略

- `InstanceId`（string，可选）：按实例 ID 过滤，值常来自已声明参数（`Ref`）。不需要过滤时 `Properties` 可为空对象。
- `RefreshOptions`（string，可选）：栈更新时的刷新策略，AllowedValues 为 `Always`（栈更新时刷新）/ `Never`（栈更新时不刷新）。官方页面未完整展示默认值，需要时查官方数据源定义核对；用户未要求时不主动填写。
- 数据源查询的是已有实例；官方资料未核实其与同栈新建实例之间的读取时序，编排时不要假定它能读到同栈刚创建的实例。需要引用同栈新建实例的 ID 时，直接对该实例资源用 `Fn::GetAtt`，不要经数据源中转。是否新建、过滤方式与查询时机属具体编排选择，不是产品全局限制。

## 输出引用

- `InstanceIds`：查询到的实例 ID 列表。
- `Instances`：实例基础信息列表，官方返回值说明列出的子字段为 `InstanceId`、`CreateTime`、`Status`；完整结构以官方数据源定义为准，引用具体子字段前先核实完整属性路径，不要凭 API/SDK 返回值推断未列出的字段。

最短片段：`{"Fn::GetAtt": ["<数据源逻辑ID>", "InstanceIds"]}`。

## 易错点

- 方向混淆：`InstanceId` 对数据源是输入过滤属性，对 Instance 资源是输出（`Fn::GetAtt`）；`InstanceIds` / `Instances` 仅是输出，不能写进 `Properties`。
- 未核实就引用 `Instances` 列表项的子字段路径。
- 假定数据源能读到同栈刚创建的实例。

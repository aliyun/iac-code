# 查询已有轻量应用服务器实例

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

`DATASOURCE::SWAS::Instance` 是只读数据源，按实例 ID 读取指定地域中单台已有轻量应用服务器的详情，不创建或修改实例。资源栈需要引用已有实例的状态、IP、套餐、镜像或资源归属信息时采用；需要资源栈统一创建、变更和释放实例时选择创建类资源，数据源不能替代创建资源。

只读单台确定实例时用本类型；需要按运行状态、套餐类型或资源组批量圈定多台实例并引用结果时，改用 `DATASOURCE::SWAS::Instances`，见[按条件批量查询已有实例](knowledge://clouds/aliyun/products/swas/batch-query-instances.md)。

## 查询输入与刷新

- `Properties.InstanceId`：必填 `String`，传入 SWAS 实例 ID；不是 ECS 实例 ID，实例必须已在指定地域存在。可引用调用方提供的 `String` 参数，不把示例或旧教程中的实例 ID 当成当前可用值。
- `Properties.RefreshOptions`：可选 `String`，控制资源栈更新时是否重新查询。有效值为 `Never` 与 `Always`，默认 `Never`；更新后需要实例最新状态（如 IP、状态、到期时间）时显式配置 `Always`，只需固定引用时保持默认即可。

```yaml
Type: DATASOURCE::SWAS::Instance
Properties:
  InstanceId:
    Ref: TargetInstanceId
```

## 返回列表

用 `Fn::GetAtt` 读取返回属性。资源定义给出的可用输出包括：

- 标识与生命周期：`InstanceId`、`InstanceName`、`RegionId`、`ResourceGroupId`、`Uuid`、`CreationTime`、`ExpiredTime`、`BusinessStatus`、`Status`、`ChargeType`、`DisableReason`、`DdosStatus`。
- 配置与归属：`PlanId`、`PlanType`、`Combination`、`ResourceSpec`、`ImageId`、`Image`、`Disks`、`NetworkAttributes`、`Tags`。
- 地址：`PublicIpAddress`、`InnerIpAddress`。

其中 `InstanceId`、`PublicIpAddress`、`Status`、`PlanId`、`ImageId`、`ResourceGroupId` 常用于输出或下游资源配置；完整字段结构以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)为准。

## 条件化查询

需要按环境决定是否查询时，在数据源资源定义和引用该数据源的输出上设置同一个 `Condition`，让资源与输出同时启用或跳过；引用该数据源的其他资源也应使用同一条件，避免引用被跳过的资源。

```yaml
Resources:
  InstanceInfo:
    Type: DATASOURCE::SWAS::Instance
    Condition: UseExistingInstance
Outputs:
  InstanceStatus:
    Condition: UseExistingInstance
```

完整属性、返回值与条件语义见[DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)。

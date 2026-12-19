# 查询已有轻量应用服务器实例

相关入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

`DATASOURCE::SWAS::Instance` 是只读数据源，按实例 ID 读取指定地域中单台已有轻量应用服务器的详情，不创建或修改实例。资源栈需要引用已有实例的状态、IP、套餐、镜像或资源归属信息时采用；需要资源栈统一创建、变更和释放实例时选择创建类资源，数据源不能替代创建资源。

只读单台确定实例时用本类型；需要按运行状态、套餐类型或资源组批量圈定多台实例并引用结果时，改用 `DATASOURCE::SWAS::Instances`，见[按条件批量查询已有实例](knowledge://clouds/aliyun/products/swas/batch-query-instances.md)。

更换查询目标、调整刷新策略或做配置迁移时，先区分只读引用切换与实际迁移，决策顺序见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/swas/config-migration.md)。

## 查询输入与刷新

- `Properties.InstanceId`：必填 `String`，传入 SWAS 实例 ID；不是 ECS 实例 ID，实例必须已在指定地域存在。可引用调用方提供的 `String` 参数，不把示例或旧教程中的实例 ID 当成当前可用值。
- `Properties.RefreshOptions`：可选 `String`，控制资源栈更新时是否重新查询，有效值 `Never`（默认）与 `Always`。`Never` 下栈更新从不刷新数据源，`Always` 下栈更新始终重新查询；需要最新状态（如 IP、状态、到期时间）或确认已读到新目标时显式设 `Always` 并触发栈更新，再回读返回的 `InstanceId` 确认已是目标实例，只需固定引用时保持默认。
- `InstanceId` 与 `RefreshOptions` 在资源定义中均标注允许更新：改这两个属性是资源栈更新，只改变读到哪台实例、是否重新查询，不会重建、变更或接管实例，也不把已有实例纳入本栈的生命周期。

把 `InstanceId` 绑到调用方参数时，必填性由参数声明本身表达：写明 `Type` 且不设 `Default`，创建资源栈时未传值就会报错。参数属性 `Required` 只影响控制台前端是否显示为必填，不参与参数验证，不能替代“无默认值”这一必填机制，也不必为表达必填额外添加。参数语法见[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

```yaml
Type: DATASOURCE::SWAS::Instance
Properties:
  InstanceId:
    Ref: TargetInstanceId
```

## 返回列表

用 `Fn::GetAtt` 读取返回属性；输出需要实例 ID 等返回值时，读取对应返回属性（如 `InstanceId`），不以 `Ref` 引用数据源资源自身代替返回属性。输入的 `Properties.InstanceId` 是查询条件，`Fn::GetAtt` 返回的 `InstanceId` 是实际读到的实例 ID：二者同名但角色不同，换绑查询目标后以返回值确认读到的确是目标实例，不能只凭属性已改动就认定切换生效。资源定义给出的可用输出包括：

- 标识与生命周期：`InstanceId`、`InstanceName`、`RegionId`、`ResourceGroupId`、`Uuid`、`CreationTime`、`ExpiredTime`、`BusinessStatus`、`Status`、`ChargeType`、`DisableReason`、`DdosStatus`。
- 配置与归属：`PlanId`、`PlanType`、`Combination`、`ResourceSpec`、`ImageId`、`Image`、`Disks`、`NetworkAttributes`、`Tags`。
- 地址：`PublicIpAddress`、`InnerIpAddress`。新建目标迁移时，连同 `NetworkAttributes` 以源、目标实例各自最新回读值做地址对照，下游引用切换见[新建实例迁移的地址对照与切流](knowledge://clouds/aliyun/products/swas/migration-address-cutover.md)。

其中 `InstanceId`、`PublicIpAddress`、`Status`、`PlanId`、`ImageId`、`ResourceGroupId` 常用于输出或下游资源配置；完整字段结构以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)为准。

本页输入与返回属性名已按上述资源定义核对，编写模板时优先直接采用；何时才需要查官方资源定义或 `GetResourceType`、远端资料不可用时怎么处理，见入口的“资料查阅顺序”：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 放行下游引用前的可用性核对

查询成功只代表找到了目标实例；`Status` 为运行中（`Running`）只回答实例运行状态，不等于服务器能继续承载业务。[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)把 `Status`（实例状态）、`BusinessStatus`（服务器业务状态）、`DdosStatus`（DDoS 状态）、`DisableReason`（资源被禁用的原因）、`ExpiredTime`（到期时间）列为各自独立的返回字段，任一维度正常不能推出其余维度正常。把状态、IP 等结果交给输出或下游资源引用、据此判断服务器能否继续承载业务前，按症状逐字段核对：

| 症状 | 应核对的返回字段 | 判断与对是否继续引用的影响 |
| --- | --- | --- |
| 实例被禁用或不可用 | `Status`、`DisableReason`，对照 `BusinessStatus` | `Disabled` 表示不可用（该取值在[批量资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)中明确）；实例不可用或 `DisableReason` 非空时不按可服务放行，先按返回的禁用原因处置并重新查询确认恢复，再把状态、IP 交给下游引用。改写引用方式或反复重试不会恢复服务。 |
| 疑似到期 | `ExpiredTime` 与当前时间比较，结合 `BusinessStatus`、`ChargeType`（计费方式） | 已到期或临近到期时先落实续费或改用其他实例并复查，再决定是否继续引用；不能只凭 `Status` 仍为运行中判断未到期。到期后的具体业务影响以官方定义为准，不据字段名推断。 |
| 疑似攻击封禁（运行中但公网不可达） | `DdosStatus`，对照 `Status`、`BusinessStatus` | `DdosStatus` 独立反映 DDoS 状态；即使 `Status` 为运行中，DDoS 状态异常时公网访问仍可能受限，`PublicIpAddress` 可读不代表公网可访问。封禁未解除前公网入口不按可用处理，先按官方防护指引确认原因并恢复、重新查询后，再放行公网相关引用；内网引用与公网入口分开判断。 |

核对要点：

- 公网不可达未必是封禁：先按[防火墙与网络互通](knowledge://clouds/aliyun/products/swas/firewall-and-network.md)排除入方向未放行，再结合 `DdosStatus` 判断。
- 各维度相互独立、可能同时异常，任一维度未排除问题时不默认放行引用；`DisableReason` 为空也不代表未到期或未被攻击封禁。各字段具体取值含义以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)为准，本清单不臆测取值枚举或云端处理结果；处理与恢复操作以[轻量应用服务器官方文档](https://help.aliyun.com/zh/simple-application-server/)对应指引为准。
- 核对须基于最新结果：`RefreshOptions: Never` 时栈更新不重新查询，结果可能不反映实例在资源栈之外的续费、解封或禁用；需要最新状态时按上文设为 `Always` 并触发栈更新重新查询，取舍见“查询输入与刷新”。
- 任一维度异常时，不把该实例按“可服务”交给下游；先处理原因，重新查询确认上述维度均正常后再放行引用，不要用条件跳过或反复重试绕过不可用实例。
- 批量查询同样有不可用状态与禁用原因字段：筛 `Disabled` 圈定被禁用实例，结合结果元素中的 `DisableReason` 定位，见[按条件批量查询已有实例](knowledge://clouds/aliyun/products/swas/batch-query-instances.md)。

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

## 常见配置故障

- 资源声明位置：数据源资源与创建类资源一样写在模板的 `Resources` 段，ROS 模板顶层没有 `Datasources` 段；数据源除作用是查询外，引用、依赖、更新等能力与普通资源相同，放进其他顶层段会让资源不被识别。见[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)与[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)。
- 查询失败或查错实例：核对 `Properties.InstanceId` 是否显式绑定提供 SWAS 实例 ID 的 `String` 参数或值；不要把环境开关、交付标志等控制类参数误绑到该属性，也不要误用其他资源的输入属性。本类型 `InstanceId` 是必填的单个 `String`，批量数据源的 `InstanceIds` 是可选的实例 ID 列表，类型与必填性都不同，不能互换，见[按条件批量查询已有实例](knowledge://clouds/aliyun/products/swas/batch-query-instances.md)。
- 类型或输出错误：本类型是只读查询，输入仅 `InstanceId` 与 `RefreshOptions`；`Fn::GetAtt` 只能取资源定义列出的返回属性，不套用创建类资源或其他数据源的属性名，也不把返回字段写进 `Properties` 输入。
- 查询结果与控制台不一致：先确认 `RefreshOptions` 是否仍为默认 `Never`（见上文刷新说明），再核对实例 ID 与部署地域是否正确；仍不符时在控制台或用 `SWAS-OPEN` 查询接口核实实例实际状态，再下结论。

完整属性、返回值与条件语义见[DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)。

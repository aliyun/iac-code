# 跨栈复用已有 PAI-DSW 实例并改绑查询目标

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

旧栈已经用 `DATASOURCE::PaiDswApi::Instance` 查询一台栈外 DSW 实例，现在要把引用目标换成另一台栈外实例，并继续读取规格、镜像与工作空间作为迁移基线时采用本页。改绑只切换只读查询目标：数据源不创建、修改或删除实例，不迁移实例配置，也不接管或保护原实例。字段基础、输出集合与同栈串联用法见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

## 改绑前判别

1. **确认目标实例仍由栈外流程维护**：实例应由控制台、其他栈或负责团队继续创建和维护。数据源查询成功不等于本栈接管或保护原实例，实例的创建、变更与删除责任不因改绑而转移。
2. **区分切换引用与迁移实例**：改绑 `Properties.InstanceId` 只把只读查询条件从旧实例换到新实例，不会迁移旧实例的规格、镜像或工作空间。`EcsSpec`、`ImageUrl`、`WorkspaceId` 是查询返回结果，不是可写入目标实例的迁移输入。需要真正新建或变更实例时，另行评估 `ALIYUN::PaiDswApi::Instance` 及其更新边界，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；创建资源替换、导入和删除保护不在本页证据范围内，需另查[ALIYUN::PaiDswApi::Instance 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)与[PAI 官方文档](https://help.aliyun.com/zh/pai/)。
3. **确定迁移基线**：以调用方指定的新实例 ID 为目标，并按业务需要记录 `EcsSpec`、`ImageUrl`、`WorkspaceId` 等需保留比较的属性；其余可用输出见查询页。读到的值是查询结果，可作为核对基线，但不构成已完成的配置迁移。

## 刷新决策与改绑后验证

[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)标注 `InstanceId` 必填且允许更新，`RefreshOptions` 可选且允许更新；`RefreshOptions` 取值为 `Never`（默认）与 `Always`，`Never` 表示栈更新时不刷新数据源资源，`Always` 表示栈更新时重新查询。这两项“允许更新”只作用于数据源查询输入与刷新策略，不表示实例可迁移，也不表示实例配置可经数据源改写。

- 需要栈更新后读取新目标时，显式设置 `RefreshOptions` 为 `Always`；沿用默认 `Never` 时不能默认“改了 `InstanceId`，输出就自动反映新实例”，历史输出可能仍来自改绑前的查询目标。
- 改绑并重查后，用 `Fn::GetAtt` 逐项核对 `InstanceId`、`EcsSpec`、`ImageUrl`、`WorkspaceId` 与目标实例一致，再把输出交给下游引用或用作迁移基线。任一项不符时，先复核 `Properties.InstanceId` 绑定与 `RefreshOptions`；仍无法解释时按[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)排查，不要带着旧值继续推导结论。
- 查询与核对只能证明数据源在查询时点返回了目标实例属性，不能证明实例配置已迁移、实例仍在运行或云端变更已成功；库存、权限、实例状态与部署结果属运行时事实，未确认时保持未知。

## 容易踩的坑

- 把“`InstanceId` 允许更新”读成“实例可迁移”或“可经数据源改写实例配置”：数据源只读，不承载实例生命周期操作。
- 只改实例 ID 就沿用历史输出：默认 `Never` 下栈更新不刷新数据源资源，历史输出可能仍来自改绑前的查询目标。
- 把查询成功当作接管或保护原实例：查询结果与实例所有权、保护状态无关。
- 把读到的 `EcsSpec`、`ImageUrl`、`WorkspaceId` 当作已迁移的配置：它们是只读查询结果，可作为基线，不构成迁移承诺。
- 用创建资源替换、导入或删除保护表达改绑：这些路径不在已核实证据范围内，未确认前保持未知，不据此承诺结果。

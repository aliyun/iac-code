# 配置迁移与既有实例保护（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页只展开既有实例变更；创建期规划见[新建搜索引擎实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)，查询与刷新见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)，接入前核对见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)。

## 何时采用

实例已建成，要调整查询/数据节点数量、节点规格、单节点存储，或更换网络、账号口令、计费方式时，先判断能否在栈内变更，再决定迁移还是保持模板不动；不要直接改模板属性后更新资源栈。

## 第一步：核对目标属性是否不可更新

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)把 `QrsNum`、`QrsSpec`、`SearcherNum`、`SearcherSpec`、`SearcherDocSize`、`VpcId`、`VSwitchId`、`UserName`、`Password`、`ChargeType` 十项全部标为必填且「允许更新：否」。该资源没有可原地修改的属性；把这些属性改成新值再更新栈，不会原地生效，容量与规格应在创建期定稿（定稿流程见[创建前容量配置归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)）。目标属性不在清单内时，先用 ROS `GetResourceType` 复核「允许更新」标记。

## 第二步：核实变更对栈和既有实例的实际后果

「不允许更新」只说明不能原地修改，不等于一定替换或删除；实际后果由 ROS 更新语义与更新选项决定：

- 修改更新只改属性、物理 ID 不变；属性不支持直接修改时才走替换更新——删除后重建、物理 ID 变化，且须在更新时显式开启「启用替换更新」（[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。把资源声明从模板删除走删除逻辑，不是替换更新。
- `UpdateStack` 与 `CreateChangeSet`（仅 UPDATE 类型更改集生效）的 `ReplacementOption` 取值 `Enabled`/`Disabled`（默认），修改更新优先级高于替换更新（[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)、[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。默认不启用替换时，更新不支持修改更新的资源会导致栈更新失败并尝试回滚（[什么是更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)）。
- 先预览：`PreviewStack` 按资源返回 `Action`（`Add`/`Modify`/`Remove`），`Modify` 时给出 `Replacement`（`True` 替换、`False` 修改、`Conditional` 运行时确定）（[PreviewStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack)）。也可 `CreateChangeSet` → `GetChangeSet` 查看变更 → 确认后 `ExecuteChangeSet`；创建更改集不改动栈（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/use-change-sets-to-update-a-stack)）。
- 更改集只预览变化，不检查账号限制、不支持更新、权限不足等执行期失败；预览通过不等于更新必然成功。出现 `Remove`、`Replacement` 为 `True`/`Conditional`，或旧实例物理 ID 会变化时，按可能替换/删除准备保护与迁移，核实前不承诺「不会动既有实例」。

## 第三步：在两条路径中选择

- **A. 新建实例、迁移数据并切换连接地址引用**：适合必须变配、业务能接受新连接地址与双实例并行的场景。用新逻辑 ID 声明新实例，不要复用旧逻辑 ID 期待原地变配。ROS 只创建实例，不搬运索引数据；经产品支持的数据导入/推送通道写入或全量导入新实例，具体方式按[OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/)核实，勿虚构接口。新旧并行校验检索结果与时效后再切换；并行期两个实例均按量付费，注意双份成本。旧实例先按下节保护，确认数据完整且无流量后再下线。
- **B. 不在模板内做此变更**：适合不能承受替换、连接地址变化或数据重灌，或后果尚未核实的场景。模板保持原值；是否存在产品侧变配通道查 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/)或提交工单确认，不据 ROS 文档推断。若产品侧已调整，记录模板与实际配置漂移，避免后续栈更新按旧值覆盖或触发替换。
- 选择依据：预览/更改集的 `Action` 与 `Replacement`、业务是否允许连接地址变化与短暂中断、数据能否重灌、旧实例是否必须保留；不要凭「不允许更新」直接选替换。

## 切换连接地址与实例 ID 引用

新实例可用输出仍是 `Endpoint` 与 `InstanceId`；引用规则见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「输出与衔接」，查询侧输出见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。把下游资源属性与 `Outputs`（含挂条件的输出项）逐项改到新逻辑 ID，不要硬编码连接地址：

```json
{ "Fn::GetAtt": ["<新实例逻辑ID>", "Endpoint"] }
```

取实例 ID 时把属性名换成 `InstanceId`。跨栈复用新实例时以新实例 ID 或资源组重新查询并重新核对，见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)与[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)，不要沿用旧实例 ID 过滤。切换前保留旧引用表达式以便回退，切换后回读全部引用点，确认无旧逻辑 ID；替换后的新实例物理 ID 与连接地址均与原实例不同，漏改会指向已删除实例。迁移完成前不要从模板删除旧实例声明。

## 保护既有实例的已核实做法

- 不启用替换更新：保持 `ReplacementOption` 默认 `Disabled`，只有明确接受替换才改为 `Enabled`，并先经 `PreviewStack` 或更改集确认无删除/替换。
- 资源栈策略 `StackPolicy`：对旧实例逻辑 ID 写显式 `Deny`，`Action` 可用 `Update:Modify`、`Update:Delete`、`Update:*`；`Update:Replace` 是保留值且当前不支持，不能靠它阻止替换。`Deny` 覆盖 `Allow`，设置后默认拒绝未显式允许的更新；策略仅在栈更新期生效，不是访问控制，也不约束栈外操作（[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)）。局部片段：

```json
{"Effect": "Deny", "Action": "Update:*", "Principal": "*", "Resource": "LogicalResourceId/<旧实例逻辑ID>"}
```

  确需更新受保护资源时用仅本次生效的临时覆盖策略为该资源显式 `Allow`；下线旧实例前先调整策略。ROS 更新时会自动更新引用了被更新资源的其他资源，若它们同样受保护，预览时一并确认。
- 资源级 `DeletionPolicy`：官方取值 `Delete`（从栈移除时同时删除资源）与 `Retain`（仅从栈移除、保留资源本身），与 `Type`、`Properties` 同级，不写入 `Properties`（[资源定义](https://help.aliyun.com/zh/ros/user-guide/resources)）。默认值与替换更新时的保护行为未给出：需要保留时显式写 `"DeletionPolicy": "Retain"`，防替换仍以不开启替换更新＋栈策略为准。迁移完成后先设 `Retain` 再移除声明，并清理 `Resources`/`Outputs` 相关项；资源保留在栈外，确认数据与流量切换后再从产品侧释放。
- 整栈删除：`DeleteStack` 的 `RetainResources` 与 `DeletionPolicy` 配合——`Retain` 的资源无论是否列入 `RetainResources` 都保留；`Delete` 的资源是否保留由 `RetainResources` 是否包含它决定（[资源定义](https://help.aliyun.com/zh/ros/user-guide/resources)）。不要只靠删栈时临时清单。
- 栈级删除保护：`DeletionProtection` 取值 `Enabled`（默认 `Disabled`），创建栈时设置或用 [SetDeletionProtection](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-setdeletionprotection) 修改，防止整栈误删，与资源级保护叠加（[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)）。
- 流程与数据保护：保留旧实例资源声明；切换与回退窗口内旧实例不下线、不删数据；口令等敏感输入仍按创建期规则经 `NoEcho` 参数传入。
- ROS 官方 Resources 文档通用资源属性包括 `DeletionPolicy`、`DependsOn`、`Condition`、`Count` 等，未见 AWS CloudFormation 的 `UpdateReplacePolicy`，勿照搬属性名。

## 易错边界与待核实项

- 避免两种错误预设：以为改属性能原地生效；以为改属性必然触发替换或删除。默认 `Disabled` 时是更新失败并尝试回滚，替换需显式开启。
- `DeletionPolicy: Retain` 或栈策略不能让属性原地生效。
- 切换引用只改 `Outputs`，漏改仍指向旧逻辑 ID 的下游资源。
- `ChargeType` 同样不可更新；变配走本页迁移决策，不能靠数据源完成。
- 待核实：`QrsSpec`/`SearcherSpec` 枚举、`SearcherDocSize` 单位与范围、本资源是否支持替换更新、`Retain` 在替换更新中的行为；用 `GetResourceType`、官方文档与更改集结果确认后再写入结论。

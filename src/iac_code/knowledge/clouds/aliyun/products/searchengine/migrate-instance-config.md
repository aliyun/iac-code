# 配置迁移与既有实例保护（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页只展开既有实例变更：实例已建成，要调整查询/数据节点数量、节点规格、单节点存储，或更换网络、账号口令、计费方式时，先判断能否在栈内变更，再决定迁移还是保持模板不动，不要直接改模板属性后更新资源栈。创建期规划见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。本页只适用于已建成实例的变更；实例创建失败不适用本页迁移与替换更新路径，按[实例创建失败分诊](knowledge://clouds/aliyun/products/searchengine/create-instance-failure-triage.md)回到创建期条件核对。

## 第一步：核对目标属性是否不可更新

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)把[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)列出的十项创建属性全部标为「允许更新：否」，该资源没有可原地修改的属性；必填清单以入口为准，本页不重复。把这些属性改成新值再更新栈不会原地生效，容量与规格应在创建期定稿。目标属性不在清单内时，先用 ROS `GetResourceType` 复核「允许更新」标记。改计费（含想改预付费）同样走本页两条路径，且路径 A 新建实例仍只有 `Postpay`，迁移得不到预付费实例；新建前即要求非按量付费的适用性判断见[非按量付费新建闸门](knowledge://clouds/aliyun/products/searchengine/new-instance-billing-gate.md)。数据源只读，不能完成变配。

## 第二步：核实变更对栈和既有实例的实际后果

「不允许更新」只说明不能原地修改，不等于一定替换或删除；实际后果由 ROS 更新语义与更新选项决定：

- 修改更新只改属性、物理 ID 不变；属性不支持直接修改时才走替换更新——删除后重建、物理 ID 变化，且须在更新时显式开启「启用替换更新」（[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。把资源声明从模板删除走删除逻辑，不是替换更新。
- `UpdateStack` 与 `CreateChangeSet`（仅 UPDATE 类型更改集生效）的 `ReplacementOption` 取值 `Enabled`/`Disabled`（默认），修改更新优先级高于替换更新（[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)、[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。默认不启用替换时，更新不支持修改更新的资源会导致栈更新失败并尝试回滚（[什么是更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)）。
- 先预览：`PreviewStack` 按资源返回 `Action`（`Add`/`Modify`/`Remove`），`Modify` 时给出 `Replacement`（`True` 替换、`False` 修改、`Conditional` 运行时确定）（[PreviewStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack)）。也可 `CreateChangeSet` → `GetChangeSet` 查看变更 → 确认后 `ExecuteChangeSet`；创建更改集不改动栈（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/use-change-sets-to-update-a-stack)）。
- 更改集只预览变化，不检查账号限制、不支持更新、权限不足等执行期失败；预览通过不等于更新必然成功。出现 `Remove`、`Replacement` 为 `True`/`Conditional`，或旧实例物理 ID 会变化时，按可能替换/删除准备保护与迁移，核实前不承诺「不会动既有实例」。

## 第三步：在两条路径中选择

- **A. 新建实例、迁移数据并切换连接地址引用**：适合必须变配、业务能接受新连接地址与双实例并行的场景。用新逻辑 ID 声明新实例，不要复用旧逻辑 ID 期待原地变配。ROS 只创建实例，不搬运索引数据；经产品支持的数据导入/推送通道写入或全量导入新实例，具体方式按 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/) 核实，勿虚构接口。新旧并行校验检索结果与时效后再切换；并行期两个实例均按量付费，注意双份成本。旧实例先按下节保护，确认数据完整且无流量后再下线；观察期与释放时点见下文同名小节。
- **B. 不在模板内做此变更**：适合不能承受替换、连接地址变化或数据重灌，或后果尚未核实的场景。模板保持原值；是否存在产品侧变配通道查 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/) 或提交工单确认，不据 ROS 文档推断。若产品侧已调整，记录模板与实际配置漂移，避免后续栈更新按旧值覆盖或触发替换。
- 选择依据：预览/更改集的 `Action` 与 `Replacement`、业务是否允许连接地址变化与短暂中断、数据能否重灌、旧实例是否必须保留；不要凭「不允许更新」直接选替换。

## 切换连接地址与实例 ID 引用

新实例可用输出仍是 `Endpoint` 与 `InstanceId`。把下游资源属性与 `Outputs`（含挂条件的输出项）逐项改到新逻辑 ID，不要硬编码连接地址：

```json
{ "Fn::GetAtt": ["<新实例逻辑ID>", "Endpoint"] }
```

取实例 ID 时把属性名换成 `InstanceId`。跨栈复用新实例时以新实例 ID 或资源组重新查询并重新核对，查询与绑定按[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)、适用性按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)，不要沿用旧实例 ID 过滤。切换前保留旧引用表达式以便回退，切换后回读全部引用点确认无旧逻辑 ID；替换后的新实例物理 ID 与连接地址均与原实例不同，漏改会指向已删除实例。迁移完成前不要从模板删除旧实例声明。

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

## 并行期时间换算与旧实例释放时点

路径 A 并行期常按 `DATASOURCE::SearchEngine::Instances` 只读返回的 `Instances` 详情读取新实例 `CreateTime`/`UpdateTime`，计算运行时长、判定观察期是否结束与何时释放旧实例。[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)明确：两字段均按 ISO8601 标准表示，并需要使用 UTC 时间，格式 `yyyy-MM-ddTHH:mm:ssZ`；`Z` 是 UTC 标记，不带本地时区偏移。

- **典型错法**：把该字符串的时钟值直接当本地时间与东八区时钟作差。UTC 转东八区要加 8 小时，漏换算会把时长多算约 8 小时（其他时区按其 UTC 偏移计），观察期看似提前满足，旧实例被提前释放、失去回滚退路。
- **换算步骤**：① 先按[实例列表基数与目标身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)用目标实例 ID 全等唯一定位要取时间字段的详情项，不按 `CreateTime`/`UpdateTime` 先后挑选或猜新实例；② 确认参与比较的时钟时区，把字段按 UTC 解析后换算到该时区（东八区加 8 小时），或把本地时钟换算为 UTC；③ 同时区相减得运行时长，并记录字段、原值、目标时区与换算后时间；④ 释放判定只看换算后的时间差是否满足观察期，不看字符串表面时间或未换算差值。
- **可检查示例**：`CreateTime` 为 `2026-01-01T02:00:00Z`、东八区本地时钟为 `2026-01-02 02:00:00` 时，换算后创建时间是 `2026-01-01 10:00:00`（+08:00），真实运行 16 小时；把 `02:00` 当本地时间会算成 24 小时。观察期为 24 小时时，错误口径立即判为可释放，正确口径还须再等 8 小时。
- **释放时点口径**：换算只回答观察期是否结束；实际释放仍须顺序满足——引用已切换并回读无旧逻辑 ID、数据与流量确认、旧实例按上节保护后按计划移除，才从产品侧释放。任一项未满足继续并行、保留回滚退路。
- **字段语义与证据边界**：官方仅说明 `CreateTime` 为实例创建时间、`UpdateTime` 为实例更新时间，未说明二者代表数据迁移完成或观察期起点；观察期以业务事件为起点时用该事件记录时间并统一时区比较，勿把 `UpdateTime` 当迁移完成时间。时间值以本次实际返回为准，重查规则按[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)的 `RefreshOptions`；比较属人工或外部决策，不在模板内做时间运算或自动分支。

## 易错边界与待核实项

- 不要预设「改值能原地生效」或「改值必然替换/删除」；实际后果按第二步的预览与更新选项判定。
- `DeletionPolicy: Retain` 或栈策略不能让属性原地生效；切换引用只改 `Outputs` 会漏改仍指向旧逻辑 ID 的下游资源。
- 待核实：`QrsSpec`/`SearcherSpec` 枚举、`SearcherDocSize` 单位与范围、本资源是否支持替换更新、`Retain` 在替换更新中的行为；用 `GetResourceType`、官方文档与更改集结果确认后再写入结论。

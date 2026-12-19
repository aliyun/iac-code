# 配置迁移与既有实例保护（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页只适用于已建成实例的变更（节点数量/规格/单节点存储、换网络、口令或计费）：先判断能否在栈内变更再选路径，勿直接改属性后更新栈。创建期规划见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)；创建失败按[实例创建失败分诊](knowledge://clouds/aliyun/products/searchengine/create-instance-failure-triage.md)回创建期核对。

## 切换前决策顺序（直达索引）

承接入口「决策顺序与定点查阅路径」第 5 步，用于路径 A 迁移完成后、切换前：按序判定，前序未过不进下一步，输入未变不重复更新栈，每步只读所指小节；下文小节是资料库，不是阅读顺序。变更可行性见第一至三步。

1. **资源选型**：旧实例与已存在新实例只读 `DATASOURCE::SearchEngine::Instances`，不接管生命周期；仅路径 A 需栈新建才按第三步用新逻辑 ID 声明 `ALIYUN::SearchEngine::Instance`，勿误新建。读[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)「资源选型」「是否声明数据源」。
2. **重查前先定刷新策略**：先按入口「是否声明数据源」定 `RefreshOptions`（默认 `Never`）再查询或更新栈；确需重查再读[身份核对](knowledge://clouds/aliyun/products/searchengine/instance-list-target-identity.md)「重查的前置条件与停止边界」。
3. **目标身份唯一核对**：未唯一停止；读身份核对同页「空、单、多分支的放行与停止条件」。
4. **切换可用性闸门**：未通过不切换；读[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)「核对顺序」，另给期望资源组时先读同页「期望资源组的复用放行条件」。
5. **时长换算**：未满足观察期不释放；读本页「并行期时间换算与旧实例释放时点」。
6. **旧实例释放顺序**：引用切换回读→数据与流量确认→保护后移除→产品侧释放；读本页「切换连接地址与实例 ID 引用」「保护既有实例的已核实做法」及「并行期时间换算与旧实例释放时点」的「释放时点口径」；任一项未满足继续并行。

## 第一步：核对目标属性是否不可更新

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)把入口所列十项创建属性全部标为「允许更新：否」，改值更新栈不会原地生效，容量与规格创建期定稿。目标属性不在清单内时，先用 ROS `GetResourceType` 复核「允许更新」标记。改计费（含预付费）同走本页两条路径；路径 A 新建仍只有 `Postpay`，得不到预付费实例，非按量付费前提见[非按量付费新建闸门](knowledge://clouds/aliyun/products/searchengine/new-instance-billing-gate.md)。

## 第二步：核实变更对栈和既有实例的实际后果

「不允许更新」只说明不能原地修改，不等于一定替换或删除；实际后果由 ROS 更新语义与更新选项决定：

- 修改更新只改属性、物理 ID 不变；属性不支持直接修改才走替换更新——删除后重建、物理 ID 变化，须显式开启「启用替换更新」（[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。从模板删除声明走删除逻辑，不是替换更新。
- `UpdateStack` 与 `CreateChangeSet`（仅 UPDATE 类型更改集生效）的 `ReplacementOption` 取值 `Enabled`/`Disabled`（默认），修改更新优先级高于替换更新（[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)、[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。默认不启用替换时，更新不支持修改更新的资源会失败并尝试回滚（[什么是更改集](https://help.aliyun.com/zh/ros/user-guide/change-set-management/)）。
- 先预览：`PreviewStack` 按资源返回 `Action`（`Add`/`Modify`/`Remove`），`Modify` 时给出 `Replacement`（`True` 替换、`False` 修改、`Conditional` 运行时确定）（[PreviewStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack)）。也可 `CreateChangeSet` → `GetChangeSet` 查看 → 确认后 `ExecuteChangeSet`；创建更改集不改动栈（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/use-change-sets-to-update-a-stack)）。
- 更改集只预览变化，不检查账号限制、不支持更新、权限不足等执行期失败；预览通过不等于更新必然成功。出现 `Remove`、`Replacement` 为 `True`/`Conditional` 或旧实例物理 ID 将变化时，按可能替换/删除准备保护与迁移，核实前不承诺「不会动既有实例」。

## 第三步：在两条路径中选择

- **A. 新建实例、迁移数据并切换连接地址引用**：适合必须变配、能接受新连接地址与双实例并行。用新逻辑 ID 声明新实例，勿复用旧逻辑 ID 期待原地变配。ROS 只创建实例，不搬运索引数据；经产品支持的数据导入/推送通道写入或全量导入，方式按 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/) 核实，勿虚构接口。新旧并行校验检索结果与时效后再切换；并行期两实例均按量付费，注意双份成本。旧实例保护与下线见下文。
- **B. 不在模板内做此变更**：适合不能承受替换、连接地址变化或数据重灌，或后果未核实。模板保持原值；产品侧有无变配通道查 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/) 或工单确认，不据 ROS 文档推断。产品侧已调整时记录模板与实际配置漂移，避免后续栈更新按旧值覆盖或触发替换。
- 选择依据：预览/更改集的 `Action` 与 `Replacement`、能否接受连接地址变化与短暂中断、数据能否重灌、旧实例是否必须保留。

## 切换连接地址与实例 ID 引用

新实例可用输出仍是 `Endpoint` 与 `InstanceId`。把下游资源属性与 `Outputs`（含挂条件的输出项）逐项改到新逻辑 ID，不要硬编码连接地址：

```json
{ "Fn::GetAtt": ["<新实例逻辑ID>", "Endpoint"] }
```

取实例 ID 时把属性名换成 `InstanceId`。跨栈复用新实例时以新 ID 或资源组重查并重新核对（适用性按[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)），不沿用旧 ID 过滤。切换前保留旧引用以便回退，切换后回读全部引用点确认无旧逻辑 ID；新实例物理 ID 与连接地址均与原实例不同，漏改会指向已删除实例。迁移完成前不从模板删除旧实例声明。

## 保护既有实例的已核实做法

- 不启用替换更新：`ReplacementOption` 保持默认 `Disabled`（见第二步），明确接受替换才改 `Enabled` 并先预览确认无删除/替换。
- 资源栈策略 `StackPolicy`：对旧实例逻辑 ID 写显式 `Deny`，`Action` 可用 `Update:Modify`、`Update:Delete`、`Update:*`；`Update:Replace` 是保留值且当前不支持，不能靠它阻止替换。`Deny` 覆盖 `Allow`，设置后默认拒绝未显式允许的更新；策略仅在栈更新期生效，不是访问控制，也不约束栈外操作（[资源栈策略](https://help.aliyun.com/zh/ros/user-guide/stack-policies)）。局部片段：

```json
{"Effect": "Deny", "Action": "Update:*", "Principal": "*", "Resource": "LogicalResourceId/<旧实例逻辑ID>"}
```

  确需更新受保护资源时用仅本次生效的临时覆盖策略显式 `Allow`；下线旧实例前先调整策略。ROS 更新会自动更新引用被更新资源的其他资源，若同样受保护，预览时一并确认。
- 资源级 `DeletionPolicy`：官方取值 `Delete`（从栈移除时同时删除资源）与 `Retain`（仅从栈移除、保留资源本身），与 `Type`、`Properties` 同级，不写入 `Properties`（[资源定义](https://help.aliyun.com/zh/ros/user-guide/resources)）。默认值与替换更新时的保护行为未给出：需保留时显式写 `"DeletionPolicy": "Retain"`，防替换仍以不开启替换更新＋栈策略为准。迁移完成后先设 `Retain` 再移除声明并清理 `Resources`/`Outputs` 相关项；资源留在栈外，释放时点见下节。
- 整栈删除：`DeleteStack` 的 `RetainResources` 与 `DeletionPolicy` 配合——`Retain` 的资源无论是否列入 `RetainResources` 都保留；`Delete` 的资源是否保留由 `RetainResources` 是否包含它决定（[资源定义](https://help.aliyun.com/zh/ros/user-guide/resources)）。不要只靠删栈时临时清单。
- 栈级删除保护：`DeletionProtection` 取值 `Enabled`（默认 `Disabled`），创建栈时设置或用 [SetDeletionProtection](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-setdeletionprotection) 修改，防止整栈误删，与资源级保护叠加（[启用删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)）。
- 流程与数据保护：保留旧实例资源声明；切换与回退窗口内旧实例不下线、不删数据；口令等敏感输入仍按创建期规则经 `NoEcho` 参数传入。
- ROS Resources 文档的通用资源属性含 `DeletionPolicy`、`DependsOn`、`Condition`、`Count` 等；无 AWS CloudFormation 的 `UpdateReplacePolicy`，勿照搬属性名。

## 并行期时间换算与旧实例释放时点

路径 A 并行期按数据源 `Instances` 详情读新实例 `CreateTime`/`UpdateTime`，算运行时长、判观察期与释放时点。[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)明确：两字段均按 ISO8601 标准表示，使用 UTC 时间，格式 `yyyy-MM-ddTHH:mm:ssZ`；`Z` 是 UTC 标记，不带本地时区偏移。

- **典型错法**：把字符串时钟值直接当本地时间与东八区时钟作差。UTC 转东八区加 8 小时，漏换算多算约 8 小时（其他时区按其 UTC 偏移计），观察期看似提前满足，旧实例被提前释放、失去回滚退路。
- **换算步骤**：① 先按上文决策顺序第 3 步唯一定位该详情项，不按时间先后挑选；② 确认比较时钟的时区，把字段按 UTC 解析后换算到该时区（东八区加 8 小时），或把本地时钟换算为 UTC；③ 同时区相减得运行时长，记录字段、原值、目标时区与换算后时间；④ 释放判定只看换算后时间差是否满足观察期，不看表面时间或未换算差值。
- **可检查示例**：`CreateTime` 为 `2026-01-01T02:00:00Z`、东八区本地时钟为 `2026-01-02 02:00:00` 时，换算后创建时间是 `2026-01-01 10:00:00`（+08:00），真实运行 16 小时；把 `02:00` 当本地时间会算成 24 小时。观察期为 24 小时时，错误口径立即判为可释放，正确口径还须再等 8 小时。
- **释放时点口径**：换算只回答观察期是否结束；实际释放仍须顺序满足——引用已切换并回读无旧逻辑 ID、数据与流量确认、旧实例按上节保护后移除，才从产品侧释放。任一项未满足继续并行、保留回滚退路。
- **字段语义与证据边界**：官方仅说明 `CreateTime` 为创建时间、`UpdateTime` 为更新时间，未说明二者代表迁移完成或观察期起点；观察期以业务事件为起点时用该事件记录时间并统一时区比较，勿把 `UpdateTime` 当迁移完成时间。时间值以本次实际返回为准，重查规则见上文决策顺序第 2 步；比较属人工或外部决策，不在模板内做时间运算或自动分支。

## 待核实项

- `QrsSpec`/`SearcherSpec` 枚举、`SearcherDocSize` 单位与范围、本资源是否支持替换更新、`Retain` 在替换更新中的行为；经 `GetResourceType`、官方文档与更改集确认后再写结论。

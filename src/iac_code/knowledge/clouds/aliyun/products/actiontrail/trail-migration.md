# 接管已有跟踪与配置变更

返回产品入口：[操作审计（ActionTrail）](knowledge://clouds/aliyun/products/actiontrail/actiontrail.md)。

## 何时采用

账号中已手工创建、正在向 OSS 或 SLS 投递的跟踪，要纳入 ROS 模板管理并后续调整配置（读写类型、投递目标、角色等）；或需要变更既有跟踪的投递目标而不中断审计留存。本页给出逐项允许更新性结论、同名冲突规避路径、变更前置检查与审计连续性核对清单。属性取值与命名细节见[配置跟踪与启停日志](knowledge://clouds/aliyun/products/actiontrail/trail-setup.md)，完整定义见[官方 Trail schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)与 ROS `GetResourceType`。

## 逐项允许更新性与变更影响（对照官方属性表）

依据[官方 ROS 资源文档属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail)：

- `Name`：必填，**不允许更新**，同一账号内唯一。改名不是原地更新，处理行为须先核实；SLS LogStore 命名与跟踪名称绑定（`actiontrail_<跟踪名称>`），改名须走并行切换路径并为新名重新准备 LogStore。
- `EventRW`：允许更新。切换读写类型（`Read`/`Write`/`All`，默认 `Write`）改变事件覆盖范围，变更前确认审计与合规要求。
- `OssBucketName`：允许更新。新存储空间须预先创建且可写；与 `SlsProjectArn` 至少其一。
- `OssKeyPrefix`：允许更新。变更前核对新前缀合法（约束见配置专题）。
- `RoleName`：允许更新。服务关联角色名称，帮助页与 schema 摘要默认值口径不一致（见配置专题）；依赖特定角色前先核对账号实际生效角色。
- `SlsProjectArn`：允许更新。目标 SLS Project 的 ARN；Project 及其下名为 `actiontrail_<跟踪名称>` 的 LogStore 须预先创建；与 `OssBucketName` 至少其一。
- `SlsWriteRoleArn`：允许更新。向 SLS 投递时扮演的角色 ARN；省略与同账号/跨账号投递的角色要求在提供的摘录中不完整，待核实（见下方待核实项与配置专题）。

即：读写类型、投递目标与角色的调整可走栈更新；名称不是可原地修改的配置项。

## 接管既有同名跟踪：冲突与可行路径

冲突来源：`Name` 账号内唯一且不可更新，而 `ALIYUN::ACTIONTRAIL::Trail` 的语义是创建跟踪。模板直接用既有手工跟踪的同名 `Name` 新建，会撞上唯一性约束；官方资料未说明 ROS 会自动接管或替换既有同名跟踪，不得假设无损接管，同名冲突的云端实际报错行为待核实。

- 路径 A（保留既有跟踪，只纳管启停）：模板不声明 `Trail`，用 `ALIYUN::ACTIONTRAIL::TrailLogging` 经已声明参数 `Ref` 引用既有跟踪名称管理 `Enable`；投递配置调整走官方控制台/API，或待核实资源导入支持后再纳管。适合只需控制启停、不重建跟踪的场景；跟踪存在性须先确认。局部片段（`ExistingTrailName` 为已声明的 String 参数）：

```json
"ExistingTrailLogging": {
  "Type": "ALIYUN::ACTIONTRAIL::TrailLogging",
  "Properties": {"Name": {"Ref": "ExistingTrailName"}, "Enable": true}
}
```

- 路径 B（并行切换，连续性优先）：用满足命名规则且不与账号内任何既有跟踪重名的新 `Name` 在栈内创建跟踪（投递目标可复用或新建）；核对新跟踪投递正常后，再停用或删除旧跟踪。旧跟踪在模板外时，可用 `TrailLogging` 引用其名称停用（`Enable: false`），删除经官方控制台或 API 完成。并行期间事件向新旧目标重复投递，注意存储成本；旧跟踪已投递的历史数据仍留在原目标。需要沿用旧名时，旧跟踪如何处置、删除后名称能否复用属云端行为，先经官方文档核实，不臆造。
- 路径 C（先删后建同名）：先经官方流程停用并删除既有跟踪，再由 ROS 以同名创建。删除到重建之间没有跟踪投递，事件仅剩默认 90 天在线留存；已投递历史数据的保留与清理按 OSS/SLS 侧配置核实。仅在接受该空窗时选用。
- 路径 D（资源导入/纳管）：ROS 是否支持把既有跟踪导入栈管理，待核实；查询 ROS 官方资源导入文档与 `GetResourceType`，确认前不宣称可无损接管。

## 涉及不可更新属性的变更流程

1. 识别本次变更是否涉及 `Name`（官方属性表中唯一不允许更新的属性）。改变 `Name` 的取值来源同样属于名称变更：例如把 `{"Ref": "ParamA"}` 换成 `{"Ref": "ParamB"}`，两个参数都须已声明；若部署时解析出的名称不同，等同于改名，按下述改名流程处理；仅当确认解析值不变时跟踪名称才不变。参数实际取值是部署输入，离线无法确认，不臆造两者相等。
2. 查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail)或 ROS `GetResourceType`（`ResourceType=ALIYUN::ACTIONTRAIL::Trail`），确认目标属性的允许更新性与变更影响；文档未说明的处理行为（更新失败还是触发替换、替换是否删除旧跟踪、对既有跟踪与投递的影响）标注为待核实，不臆造云端结果。
3. 确需改名时走路径 B“新建—验证—停旧”，不在原资源上直接修改 `Name` 提交。
4. 变更后按下方清单核对审计连续性。

## 变更投递目标前的前置检查

1. 目标存在：OSS 存储空间已创建且可写；SLS Project 已创建，其下 LogStore 按 `actiontrail_<跟踪名称>` 命名。跟踪名称不可更新，LogStore 命名与既有名称绑定；换 Project 时新 Project 下同样要满足该命名。
2. 至少其一：从 OSS 切换到 SLS 时，先确保 `SlsProjectArn` 有效再移除 `OssBucketName`（或在同一次更新中同时提交两者），不要出现两者同时为空的中间状态；反向切换同理。
3. 角色就绪：`RoleName` 对应服务关联角色存在；SLS 投递按官方文档或 `GetResourceType` 的完整描述核对 `SlsWriteRoleArn` 权限要求（同账号/跨账号语义待核实）。
4. 命名合规：新桶名、对象前缀满足配置专题的长度与字符约束。
5. 连续性：更新目标时旧目标何时停止接收、是否存在空窗，官方摘录未说明（待核实），不假设切换原子性；变更后用 `TrailLogging` 输出核对投递健康。
6. 同栈创建目标资源时用属性引用建立依赖，确保目标先就绪。

## 审计连续性核对清单（变更与启停期间）

背景：默认仅保存最近 90 天管控事件（开箱即用，不依赖跟踪）；长期留存（等保 2.0 要求至少 180 天）与数据事件依赖跟踪投递（[什么是操作审计](https://help.aliyun.com/zh/actiontrail/product-overview/what-is-actiontrail)）。任何变更或启停前，先确认存在可用的投递跟踪，避免长期留存出现缺口。

- 变更前：记录当前配置；确认投递健康（`LatestDeliveryTime` 持续更新、`LatestDeliveryError` 无错误）；新目标资源已预创建、命名合法、角色权限就绪。
- 变更中：尽量缩短停用窗口；优先路径 B 先建新、确认新跟踪投递生效后再停旧，不要先停旧再等新；停用（`Enable: false`）期间新事件不再写入投递目标，长期留存出现缺口。
- 变更后：`IsLogging` 为 `true`；`LatestDeliveryTime` 更新、`LatestDeliveryError` 无新错误；`StartLoggingTime`/`StopLoggingTime` 与预期启停窗口一致；在 OSS/SLS 目标端确认新事件到达。这些是运行时数据，须在线查询，离线校验不宣称已验证。
- 数据事件：需单独创建数据事件跟踪并开启记录，管控事件跟踪不覆盖数据事件（配置属性见待核实项）。
- 缺口回查：90 天内可用在线查询兜底核对缺口，超窗部分只能依赖投递存储；留存时长（如等保 180 天）由 OSS/SLS 侧保存与生命周期策略保证，需另行核对。
- 全程：栈更新只改动目标跟踪相关资源；提交前核对变更集，避免误删或误替换栈内其他既有资源。

## 待核实项（先查官方，不臆造）

1. ROS 资源导入是否支持纳管既有 `ALIYUN::ACTIONTRAIL::Trail`。
2. 不可更新属性（`Name`）变更的栈行为：更新失败或替换、替换是否删除旧跟踪及投递中断影响。
3. 旧跟踪删除后同名能否立即复用；同名创建冲突的云端实际报错行为（官方文档仅给出唯一性约束）。
4. 投递目标切换的原子性与空窗。
5. 数据事件跟踪的配置属性：提供的官方摘录未列出，不臆造属性名。
6. `Name` 开头字母大小写与 `RoleName` 默认值在帮助页与 schema 摘要中的口径差异（见配置专题），依赖前核对官方 schema 与账号实际配置。
7. `SlsWriteRoleArn` 省略时及同账号/跨账号投递的完整角色要求：帮助页约束栏为“无”，schema 描述摘录在该处截断，查官方文档或 `GetResourceType` 完整描述后再配置。

查询入口：[Trail 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)、[TrailLogging 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging#concept-266645)、ROS `GetResourceType`、[操作审计文档](https://help.aliyun.com/zh/actiontrail/)（创建单账号/多账号跟踪）。

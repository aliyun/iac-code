# SchedulerX 命名空间配置迁移与既有资源保护

在调用方已给出的 ROS 模板或草稿上调整 `ALIYUN::SchedulerX::Namespace` 时（资源是否已创建都适用），先区分「允许更新的字段」与「必须保留的既有配置」，再以调用方原始模板为基线执行最小差异编辑。可更新性与输出依据 [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)属性表的「允许更新」列。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)；字段约束、参数与输出核对见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。通用最小差异纪律（不重写整份模板、未请求属性逐字保留、条件按定义语义改绑、废弃属性不据此删除、改绑输入时保留旧参数）见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)，本页只给出命名空间特有的判断。

## 何时采用

- 调用方请求修改既有命名空间的描述（`Description`），或把描述改绑到另一个输入参数。
- 调用方要求修改名称（`Name`）或 UID（`Uid`），需要判断这属于迁移而非原地更新。
- 调用方要求既有命名空间资源或其输出按某个既有条件启用，或改造既有模板中的命名空间部分。
- 条件切换新建与复用时见[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)。
- 修改后出现创建/更新报错、资源未创建或输出异常时，先按[排查命名空间创建与任务归属](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)定位，再决定是否继续最小差异修改。

## 依赖与准备

- 修改对象是调用方模板中已声明的 `ALIYUN::SchedulerX::Namespace`，以调用方提供的原始模板为唯一基线；缺少基线时先索取当前模板，不凭记忆重建，也不按新建规则补齐既有配置。草稿中 `Type` 未解析或资源尚未创建时同样以这份草稿为基线，补全类型不等于授权重写其余段落。
- 该资源用于由栈创建命名空间，不是外部命名空间的只读查询；复用外部命名空间时不改本资源，归属与复用选择见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- 命名空间是应用分组与任务的归属容器：既有的 `ALIYUN::SchedulerX::AppGroup` 的 `Namespace`、`ALIYUN::SchedulerX::Job` 的 `Namespace`/`GroupId` 绑定是既有配置的一部分，不因本次描述编辑而改变。
- 本页已含改造所需的保留与回读规则；仅在参数允许键、输出属性或跨资源绑定存疑时，才按[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)的「参数与输出核对」核对，本页不重复。

## 允许更新不等于应当修改

- 三个属性中只有 `Description` 允许更新；`Name`、`Uid` 不可更新，直接改值并期待原地生效是错误做法，按下文迁移决策顺序处理。
- 「允许更新」只说明修改该属性不触发资源替换，不构成修改授权：未被本次请求点名的既有属性，无论是否允许更新，都必须原样保留。
- 资源属性必填性与参数必填性的分层、参数允许键与输出核对顺序见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。

## 仅改描述的最小差异规则

最常见的失败是为了改一个属性重写整份模板：即使新模板合法、能通过校验，未请求的既有配置也会随之丢失，分组/任务绑定与输出跟着改变。

- 只动 `Description` 的取值或绑定，以及该请求直接引起的必要配套；`Name`、`Uid` 及其他未请求属性的名称、取值与绑定表达式（`Ref`、`Fn::GetAtt`）逐字保留。
- 按原模板中 `Description` 的基线形态选最小改法：为字面量时只改该字面量；经 `Ref` 绑定参数时保留该绑定，新描述文本由调用方在创建/更新栈时传入该参数（无 `Default` 的参数取值来自栈外输入），不要为换文本而加 `Default`、改参数名或把 `Ref` 换成字面量，调用方明确要求模板内承载新取值时才改这一处取值或绑定；原模板未声明 `Description` 时，按请求补写该属性及其直接必要的参数配套属于本次变更范围（`Description` 可选且可更新，补写不改变命名空间标识），其余属性与段落仍逐字保留。
- 其他资源（如 `ALIYUN::SchedulerX::AppGroup`、`ALIYUN::SchedulerX::Job`）及其对命名空间的绑定、`Parameters` 定义（命名、类型、默认值、元数据）、`Outputs`、`Conditions` 与其他模板段原样保留，包括看似未被引用的参数与输出；不改名逻辑 ID 或参数，不顺手重排或「整理结构」，不补服务默认值、不「补齐」可选字段。
- 不新增也不删除：描述更新本身不需要新增输出、条件、`DependsOn` 或其他资源，也不要删除既有段落。未被点名的可选属性不要借描述更新补写，尤其 `Uid` 属不可更新属性，由缺失改为显式取值超出本次请求范围，须由调用方明确要求并按迁移决策确认。
- 把 `Description` 改绑到调用方指定的输入时只替换该属性的引用：该输入已在 `Parameters` 中声明就直接引用，不重复新增同名参数；尚未声明时按调用方给定的名称与类型补声明（`Description` 是 String，参数 `Type` 用 String），这是请求直接引起的必要配套，此外不新增段落。原参数定义与命名保留，被替换下来的旧参数不删除，其余属性绑定不动。`Properties.Description` 是资源属性，`Parameters.<参数名>.Description` 只是参数说明，二者不互相授权（参数语法见[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 描述更新不改变命名空间标识：`NamespaceUid` 不变，输出仍取 `NamespaceUid`，不要因改描述而改动输出目标、条件或下游引用。
- 要求资源或输出按既有条件启用时，按 `Conditions` 中定义的语义而非条件名匹配请求，只改被点名资源/输出的 `Condition`；条件定义与未被点名的绑定不动，不新造等价条件。读取 `NamespaceUid` 的输出须与资源按同一业务条件启用：条件不成立时资源不创建，只改资源 `Condition` 会让输出指向未创建的资源，两者一起核对（条件可关联 `Resources` 与 `Outputs`，见[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)）；条件不成立导致未创建不按 UID 冲突或归属错误排查，见[排查命名空间创建与任务归属](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)。通用改绑规则见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- 描述与启用条件同时被点名时，本次差异面就是这两处加请求直接引起的配套（如新参数声明），其余段落仍逐字保留。

## Name/Uid 变更的决策顺序

`Name`、`Uid` 不可更新，不能当作原地改名。先辨明请求对象：改描述、改输出名或改参数名都不改变命名空间标识，调用方要求换标识（`Name`/`Uid`）即属替换命名空间。按以下顺序决策，方案未确认前不动手改写模板，也不擅自新建替代资源：

1. 先与调用方确认替代方案（如新建命名空间再迁移，或维持既有命名空间），同时确认旧资源处置（保留、停用或删除）以及应用分组与任务的改绑范围。
2. 评估分组与任务改绑：同栈 `ALIYUN::SchedulerX::AppGroup` 的 `Namespace`、`ALIYUN::SchedulerX::Job` 的 `Namespace` 都指向命名空间标识；Job 的 `Namespace`、`GroupId` 不可更新，任务改绑本身按[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)处理。AppGroup 属性的可更新性以官方属性表当前口径为准，不按必填性推断；删除应用分组后其关联任务不能再执行，调整前确认影响范围（见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)）。
3. 逐项核对 `NamespaceUid` 下游引用后再动手（见下节）。删除旧命名空间对分组与任务的影响以官方文档和 ROS 栈事件核实，不臆测级联结果；不得为迁移擅自重建或改动既有分组与任务。

## NamespaceUid 与下游引用的影响

- 仅改 `Description` 的原地更新不触发资源替换，`NamespaceUid` 不变：同栈 AppGroup/Job 的 `Fn::GetAtt` 引用、栈输出与外部系统引用均不受影响，无需调整。
- 若替代方案创建新的命名空间，以新资源实际返回的 `NamespaceUid` 为准逐项核对引用位置：同栈 AppGroup 的 `Namespace`、Job 的 `Namespace`、栈 `Outputs` 与外部系统；说明哪些引用随新取值变化、需要同步改绑，哪些保持不变。外部传入 UID 的参数需调用方提供新值；不要假定旧 UID 可复用或引用会自动迁移。
- 传递命名空间标识优先用已文档化的 `Fn::GetAtt` 取 `NamespaceUid`，不用名称、输入 `Uid` 或逻辑资源 ID 代替；`Ref` 返回语义未被当前依据覆盖，确需使用先核对官方定义或 ROS `GetResourceType`。
- 只改模板绑定不等于云端任务已改挂；旧命名空间是否自动删除、任务是否自动改挂，以 ROS 栈事件与官方文档可核实的行为为准。

## 变更后逐项差异回读

修正后以原模板为基线逐项对照差异，而不是只验证 JSON 可解析或模板能通过校验：

- 只有被请求字段及直接必要配套发生变化；未请求的资源、参数、输出、条件与绑定逐字一致，输出仍取 `NamespaceUid`。仅改描述时 `Name`、`Uid` 逐字未动。描述更新的预期差异面就是这一处属性，外加请求直接引起的参数声明或引用配套；回读发现第二处未请求变化时，先恢复该处再交付，不因「新模板同样能通过校验」而保留。
- 按固定顺序逐段比对键集合、命名、类型、取值与绑定表达式，确认应用分组/任务绑定、参数元数据、输出目标、条件定义与绑定都没有被顺手改动或清理：① 命名空间资源的 `Type` 与 `Properties` 键集合、各属性绑定表达式；② `Parameters` 的参数名集合与每个参数内部的键、取值（被替换下来的旧参数仍在）；③ `Outputs` 的输出名、`Value` 的 `Fn::GetAtt` 目标与 `Condition`；④ `Conditions` 的条件名与定义；⑤ 其他资源（AppGroup、Job）及其对命名空间的绑定、`DependsOn` 与模板其余段落。
- 涉及 `Name`/`Uid` 时，确认已先取得调用方对替代方案、分组/任务改绑与旧资源处置的确认，并已逐项说明 `NamespaceUid` 下游引用影响。
- 模板校验通过不代表既有配置已保留，也不代表云端归属正确；结合 ROS 栈事件与控制台实际归属核实，未执行或未查看云端时只列出待验证项，不编造错误码或云端结果。参数允许键与输出目标的核对顺序见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)

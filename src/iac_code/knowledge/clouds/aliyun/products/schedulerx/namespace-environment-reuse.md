# 按环境复用或条件创建 SchedulerX 命名空间

同一份 ROS 模板服务多套环境时，可能测试环境由栈新建 `ALIYUN::SchedulerX::Namespace`，生产环境复用调用方确认的既有命名空间。本页用于判断是否采用条件切换、固定参数复用或拆分模板，并保证应用分组、任务绑定与输出随同一业务条件一致。条件可关联 `Resources` 与 `Outputs`，资源仅在 `Condition` 为 true 时创建，属性值可用 `Fn::If` 按条件取值，依据[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)与[Fn::If 函数](https://help.aliyun.com/zh/ros/user-guide/function-if)。命名空间创建、字段约束与输出依据 [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)；固定复用或同栈创建的字段核对见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。

## 何时采用

- **条件切换**：多套环境共用同一归属链，任务与分组关系差异不大，差异集中在命名空间来源，且能用一个显式业务开关表达「新建/复用」时适用。`ALIYUN::SchedulerX::Namespace` 仅在新建分支被 `Condition` 启用；复用分支不声明该资源，也不用它查询既有命名空间。
- **固定参数复用**：所有环境都复用外部命名空间时适用。不声明 Namespace 资源、不引入条件，`Namespace` 直接绑定调用方确认的既有 UID 参数。
- **固定同栈创建**：所有环境都由栈创建命名空间时适用。直接声明 `ALIYUN::SchedulerX::Namespace`，下游用 `Fn::GetAtt` 取 `NamespaceUid`，不需要为单一来源加条件。
- **拆分模板或拆分栈**：环境差异不止命名空间来源，例如资源集合、分组关系、治理策略、所有权、审批或更新路径明显不同时适用；不要用一个复杂条件网掩盖不同业务拓扑。
- 既有 UID、外部分组归属或输出切换关系确认不了，或条件分支已经不可维护时，先补核对或拆分模板；不要强行套混合模板。

## 条件语义与标识边界

- 先核对 `Conditions` 中条件定义的函数、参数引用、比较值与操作数顺序，再按给定输入推导条件值；不要按条件名或“生产/测试”字面含义猜分支。若条件定义为“创建命名空间”，测试输入应使条件为 true，生产复用输入应使条件为 false。
- 资源 `Condition` 为 true 时才创建资源；为 false 时 Namespace 不创建，不能按 UID 冲突、归属错误或云端创建失败排查。输出 `Condition` 的语义同样按定义回读。
- `Name` 是新建分支的必填属性且不可更新；`Uid` 是可选输入、须全局唯一且不可更新，只在调用方显式提供并确认唯一时传入，不要自行生成。复用分支需要调用方确认的既有命名空间 UID，不由栈创建同 UID 资源接管。
- `ALIYUN::SchedulerX::Namespace` 用于创建命名空间，不是外部命名空间的只读查询或接管资源。传递命名空间标识优先用已核实的 `Fn::GetAtt` 取 `NamespaceUid`，不用名称、输入 `Uid`、ROS 逻辑资源 ID 或指向资源自身的 `Ref` 代替；确需 `Ref` 时先核对当前 ROS schema。
- 外部命名空间 UID 与外部分组 ID 不是栈内资源名，不能作为 `Ref`、`Fn::GetAtt` 或 `DependsOn` 的目标；`DependsOn` 只能表达栈内资源顺序，不能证明外部资源存在或归属正确。

## 绑定与输出的一致性

1. **命名空间资源**：把 `Condition` 绑定到“本环境由栈创建命名空间”的条件。条件为 false 时资源不创建，下游不能再硬读取该资源的 `Fn::GetAtt` 输出。
2. **AppGroup 与 Job 绑定**：`ALIYUN::SchedulerX::AppGroup` 的 `Namespace` 与 `ALIYUN::SchedulerX::Job` 的 `Namespace` 按同一业务条件，在“新建资源的 `NamespaceUid`”与“调用方确认的外部 UID 参数”之间切换。可以用 `Fn::If` 切换属性值，也可以用相反条件分别启用两套资源；`Fn::If` 的 true/false 分支分别返回对应取值，不要把 `ALIYUN::NoValue` 放在复用分支——AppGroup/Job 的 `Namespace` 是必填绑定，复用分支应返回外部 UID。不要只给 Namespace 资源加条件而让下游引用保持原样。
3. **分组来源与 `GroupId`**：AppGroup 是否条件创建取决于各环境是否需要创建分组，不是照抄 Namespace 的条件名。若测试同栈创建 AppGroup、生产复用外部分组，Job 的 `GroupId` 按同一业务条件在 AppGroup 资源输出 `AppGroupId` 与外部分组 ID 参数间切换；若两个分支复用同一外部分组，则确认该分组属于实际使用的命名空间，不为形成依赖重复创建。
4. **输出**：只在新建分支有意义的 Namespace UID 输出与资源使用同一 `Condition`。两类环境都需要存在的输出，按同一业务条件在新建资源 `NamespaceUid` 与外部 UID 参数间切换，或分别启用两个输出；暴露 AppGroup/Job ID 的输出也要核对资源是否在该分支创建。被条件跳过的资源不能被无条件输出读取。
5. **依赖与既有模板**：属性引用已能表达创建顺序时不额外加 `DependsOn`；只有改用参数共享且引用无法表达先后关系时，才对已声明资源显式声明依赖。改造既有模板时执行最小差异：只改被点名条件绑定与请求直接引起的绑定、输出切换，其余资源、参数、输出和条件原样保留，见[命名空间配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)与[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
6. **`Fn::If` 边界**：官方函数文档说明 `Fn::If` 可用于 `Resources` 与 `Outputs` 的属性值，按条件返回其中一个值，并可用 `ALIYUN::NoValue` 删除相应属性；本场景的 AppGroup/Job `Namespace` 与输出 UID 需要实际取值，不用该伪参数删除必填绑定。未选中分支是否求值、分支内嵌套 `Fn::GetAtt` 的执行细节未见当前依据完整说明。采用前先核对[Fn::If 函数](https://help.aliyun.com/zh/ros/user-guide/function-if)，不在本页推断缺失语义。

## 复用分支前置核对清单

1. 由调用方或资源负责人确认外部命名空间存在，并取得真实命名空间 UID；名称、自行猜测的 UID、其他环境值或 ROS 逻辑资源 ID 不能充当绑定值。
2. 确认外部应用分组同属该命名空间，且分组下有可用 worker；`Namespace` 与 `GroupId` 不匹配会导致任务归属错误或创建失败。
3. 确认外部命名空间与分组的所有者允许本栈引用，生命周期不冲突；复用分支走参数传入，不由本栈创建同 UID 资源接管，也不自行生成 UID。
4. 按条件定义核对给定输入：新建输入使新建条件为 true，复用输入使其为 false；两套参数来源可区分，避免误用另一环境的命名空间或分组输入。
5. 保证同一环境运行时两个分支互斥，只让「新建并引用其 `NamespaceUid`」或「参数复用」之一生效，避免重复创建或双头管理。
6. 若同一输出在复用分支也要返回 UID，确认外部 UID 参数会在对应栈创建或更新时提供；该参数仍遵循模板参数规则，不因未被选中的分支自动免填。

## 给定输入的回读

- **测试/新建分支（条件为 true）**：Namespace 会创建；`Name` 已提供；未指定 `Uid` 时不自行补 UID；AppGroup 与 Job 的 `Namespace` 均取该资源 `NamespaceUid`；相关输出读取该资源输出或按同一条件启用。
- **生产/复用分支（条件为 false）**：Namespace 不创建；AppGroup 与 Job 的 `Namespace` 均切换到调用方确认的外部 UID；外部分组同属该命名空间；输出被同条件跳过或切换到外部 UID；没有绑定或输出硬读取未创建资源。
- **一致性回读**：逐项列出 Namespace 资源、AppGroup 的 `Namespace`、Job 的 `Namespace` 与 `GroupId`、每个相关输出的 `Condition` 或 `Fn::If`，确认同一业务语义。发现串用条件、串用环境参数或硬引用时，只修对应绑定与输出，不顺手重构无关资源。

## 易错边界

- **只给 Namespace 资源加条件**：AppGroup/Job 绑定与输出仍硬指向该资源的 `Fn::GetAtt`，复用环境资源未创建，引用落空或报错；这不是 UID 冲突或归属错误，先按条件语义排查，见[排查命名空间创建与任务归属](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)。
- **资源与下游条件不一致**：用不同条件控制资源和下游绑定，或只按条件名而非定义语义匹配，容易造成创建与复用意图不一致。
- **误用标识**：`Uid` 是创建时的可选输入，`NamespaceUid` 是已核实的返回属性；显式 `Uid` 须全局唯一，且复用分支不要生成新 UID。
- **模板校验不证明云端状态**：JSON 或模板校验通过不代表外部命名空间存在、外部分组归属正确、worker 可用或云端任务已改挂；结合 ROS 栈事件与 SchedulerX 控制台核实，未查看云端时只列待验证项。
- **跨分支切换当普通更新**：从复用切到新建或反向切换涉及 `Name`、`Uid`、Job 的 `Namespace`/`GroupId` 等不可更新字段时按迁移处理，先确认旧资源处置与下游引用。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)
- [Fn::If 函数](https://help.aliyun.com/zh/ros/user-guide/function-if)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)

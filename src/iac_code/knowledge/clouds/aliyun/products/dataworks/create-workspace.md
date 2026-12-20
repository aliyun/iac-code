# 创建 DataWorks 工作空间

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Project`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)。既有空间的迁移、接管与删除保护见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。创建或更新报错按失败阶段分流见[排查 DataWorks 工作空间创建与配置失败](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)。

本页只处理目标空间不存在的新建路径，展开字段约束、参数映射、输出差异与条件创建；已存在、归属不明或涉及接管/保护时，先按入口决策分流并转迁移专题；已提交但创建结果不明，或创建成功后配置不符，先按排查专题分流，不直接原模板重试。

## 何时创建

- 当前栈需要创建并管理 DataWorks 工作空间，或后续配置必须由本栈创建的空间承载时，声明 `ALIYUN::DataWorks::Project`。
- 空间已由外部流程或其他模板管理时不重复创建，按入口决策与迁移专题处理；仅需读取既有空间时不声明创建型 Project，本目录未核实只读查询类资源，需查官方 ROS 资源目录，不虚构类型名。
- 仅配置路由而未提出工作空间要求时，不为补齐配套资源而创建 Project。

## 字段约束

- `ProjectIdentifier` 是官方属性表唯一必填属性；资源 schema `AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_]{2,27}$`：字母开头，总长 3–28，可含字母、数字和下划线。官方文字描述曾称可字母或数字开头；常规创建满足 schema 正则即可，仅目标环境校验失败时再查当前定义。标识不可更新，创建前确定。
- `ProjectName` 是显示名，长度 3–28；`ProjectDescription` 最长 80；二者未提供时回落到 `ProjectIdentifier`。不可混用两个长度约束，二者均不可更新。
- `ProjectMode` 允许 `2`（简单工作空间模式，官方默认值）与 `3`（标准工作空间模式）；业务指定模式时显式写入，即使等于默认值；未指定时不添加可选字段。该字段不可更新。首次创建前按环境隔离与发布流程选择模式，见[选择 DataWorks 工作空间模式](knowledge://clouds/aliyun/products/dataworks/workspace-mode.md)。
- `DisableDevelopment` 控制 Development 角色：`false` 为启用且为官方默认值，`true` 为禁用；不可更新。
- `IsAllowDownload` 控制 DataStudio 查询结果下载；当前 ROS schema 为 Boolean，用 `true`/`false`，默认 `true`。中文资源页曾以 `1`/`0` 描述，属文档差异，不要据此写整数。有明确管控要求时显式写入；不可更新。
- `ResourceGroupId` 指定工作空间所在资源组，ROS 侧不可更新。官方创建文档区分任务运行使用的 DataWorks 资源组与阿里云资源管理中的资源分组，见[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)；ROS 属性映射未明确，传值或比对前按当前资源定义与环境核对是哪一种 ID。资源组应已存在或由同栈对应资源创建；先核对资源组资源类型的输出与依赖，不假设 Project 能创建资源组。需要把资源组绑定到工作空间时另按[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)选择独立关联关系；不得仅凭同名 `ResourceGroupId` 推断本字段与关联输入等价。
- `Tags` 创建时最多 20 个；每项用 `Key`（必填）与 `Value`，路径为 `Properties.Tags[].Key` 与 `Properties.Tags[].Value`，不是资源顶层属性。官方属性表标注列表可更新但 `Key`/`Value` 子字段不可更新，不能据此推断任意合并、增删或原地编辑；列表更新语义与变更集核对见迁移专题。

## 参数承载与类型

- 可选属性只在业务或调用方明确要求时写入，不默认补齐官方可选字段，避免引入无关输入、默认值或依赖。
- 参数 `Type` 按官方属性类型选择：`ProjectIdentifier`、`ProjectName`、`ProjectDescription`、`ResourceGroupId` 为 String；`ProjectMode` 为 Number；`DisableDevelopment`、`IsAllowDownload` 为 Boolean；`Tags` 为 Json。需要参数级校验或元数据时，再按[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)核对通用写法。
- 资源 schema 的 `AllowedPattern`、长度与取值范围是资源侧校验，不默认复制到参数层；仅调用方明确要求参数级校验时声明，并使用同一约束，以免收窄允许输入或写出未要求定义。
- 必填外部输入用“不设 `Default`”表达：参数无默认值且创建栈时未传值，ROS 即报错，等效必填；官方参数字段 `Required` 仅在前端体现效果，并不影响参数校验，不能用它替代无默认值来表达必填（见[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方要求最小字段集时，参数只保留 `Type` 与其明确要求的校验或元数据，不默认补 `Description`、`Default`、`Required`、`AllowedValues`、`NoEcho`、`AssociationProperty`；这些元数据的通用写法见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，共享规范的通用默认做法与调用方明确约束冲突时以调用方为准，不据共享规范补写未要求字段。
- 整数与布尔属性不写成字符串：`ProjectMode` 的 `2`/`3` 是整数；Boolean 不写 `1`/`0`。
- `ProjectIdentifier` 的引用目标是承载工作空间标识的参数或字面量。模板同时存在显示名、工作空间 ID 或其他业务参数时，按调用方明确绑定选择，不按参数名相似度推断；逐资源核对调用方的明确绑定、其余参数按调用方约定的命名与下游引用，检查是否误用另一资源的输入或语义不同的业务开关参数。可检查信号：标识属性所引参数的 `AllowedValues` 或取值域仅为启用/暂停等业务开关枚举，与标识语义不符即属误绑；应改回真正承载该属性取值的输入，而不是改属性名、资源类型或给开关参数扩值。调用方改用新输入后，未被引用的旧标识参数可保留，其存在不改变取值来源。

## 依赖与输出

- Project 可独立声明；本目录未核实其必须依赖其他 DataWorks 资源。资源组等配套资源各自按 schema 建立真实依赖，不虚构 Project 与 Route 的直接属性关联。
- 按条件创建或跳过 Project 时，资源与读取其属性的输出使用同一条件，避免资源被跳过后输出仍尝试取属性；通用条件写法见[ROS 条件（Conditions）语法](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- 工作空间 ID 输出名存在文档差异：ROS `GetResourceType` 摘要、离线中文摘录与[英文资源定义](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dataworks-project)返回值表列 `Id`；当前中文资源定义返回值表与中英文官方示例使用 `ProjectId`。两者均指工作空间 ID。已核对摘要支持 `Id` 时优先用 `Id`，不照抄官方示例的属性名；既有模板已指定且属性名在已核实返回清单内时保留。供资源组关联引用时还须满足关联 `ProjectId` 的 Integer 约束，见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。摘要未覆盖、与既有模板冲突、版本差异或部署后输出报错时，查目标环境当前 schema。
- 其余可用输出包括 `ProjectIdentifier`、`EnvTypes`、`IsDefault`、`ProtectedMode`、`ResidentArea`、`SchedulerMaxRetryTimes`、`SchedulerRetryInterval`、`TablePrivacyMode`；它们是创建返回的只读输出，不要写入 `Properties` 以期改配。`ProtectedMode` 与栈删除保护、资源删除策略的区别见迁移专题。
- 上述返回清单属于创建型 Project；改用只读查询类资源时另行核对返回属性，不互相套用。
- 输出工作空间 ID 用 `Fn::GetAtt` 读取创建返回的 ID 属性，不用 `Ref` 指向资源自身代替 ID，也不用输入 `ProjectIdentifier` 回显代替 ID；`Ref` 对 Project 的返回语义未在已核实摘要中给出，依赖前先查当前 schema。

## 易错边界

- `ProjectIdentifier` 是必填且不可更新的工作空间标识；工作空间 ID 是创建后的只读输出。不要虚构未确认的 `ProjectId` 输入属性，也不要把工作空间 ID 或其他资源输出当作 `ProjectIdentifier` 输入；下游按标识与 ID 各自语义传参。
- 不要把 `ProjectDescription` 的 80 上限当作显示名或标识上限，也不要依据文字描述放宽 `ProjectIdentifier`。
- Project 返回清单不含 Route 的 `RouteId`、`ResourceId`，可写属性不含 `DestinationCidr`、`NetworkId`、`DwResourceGroupId`；不跨资源套用输出名或输入字段。
- “仅 `ProjectIdentifier` 必填”不是所有部署形态的完整校验白名单：`GetResourceType` 摘要提示其他部署模式可能有条件必选项。常规创建只写已确认字段；采用非默认形态或报必填缺失时，查[当前资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)补齐，不预先猜测。

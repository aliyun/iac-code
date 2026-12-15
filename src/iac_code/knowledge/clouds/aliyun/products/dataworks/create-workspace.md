# 创建 DataWorks 工作空间

产品入口见[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Project`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)。已有空间的配置迁移、接管与删除保护见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。

读取顺序：先确认目标空间是否已存在。未部署草稿且目标空间不存在时，本页用于核对创建型字段、参数绑定与输出；已存在、归属不明或需要接管/删除保护时，先转上述迁移专题，不要在本页推断导入或原地改配能力。

## 何时创建与复用

- 当前栈需要创建并管理 DataWorks 工作空间，或后续配置必须由本栈创建的工作空间承载时，声明 `ALIYUN::DataWorks::Project`。
- 工作空间已由其他流程或模板管理时，不重复创建；需要引用其结果时，传入已确认且符合目标资源 schema 的标识。声明 Project 本身不等于接管既有空间。
- 仅需读取既有空间信息而非创建时，不要声明创建型 Project；本目录未核实工作空间的只读查询类资源，需要时查询官方 ROS 资源目录，不虚构类型名。
- 仅需要配置路由而未提出工作空间要求时，不要为了补齐配套资源而创建 Project；是否需要工作空间以业务配置为准。

## 命名与工作空间模式

- `ProjectIdentifier` 是官方属性表中唯一标注必填的属性，资源 schema 的 `AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_]{2,27}$`：字母开头，总长 3–28，可含字母、数字和下划线。官方文字描述曾称可字母或数字开头，取值满足该正则即可通过资源侧校验。该字段不可更新，创建前应确定标识。
- `ProjectName` 是显示名，长度 3–28；`ProjectDescription` 最长 80。二者未提供时都会回落到 `ProjectIdentifier`，不要把两个长度约束混用。两者同样标注不可更新。
- `ProjectMode` 允许 `2` 与 `3`：官方资源定义标注 `2` 为简单工作空间模式且为默认值，`3` 为标准工作空间模式。业务指定模式时应显式写入，即使等于默认值；未指定时不为了“显式”而添加可选字段。该字段不可更新，迁移前必须比对。

## 权限、归属与标签

- `DisableDevelopment` 控制 Development 角色：`false` 为启用且是官方默认值，`true` 为禁用。只有业务要求控制该行为时才写入；该字段不可更新。
- `IsAllowDownload` 控制 DataStudio 查询结果是否允许下载。类型以当前 ROS schema 的 Boolean 为准，用 `true`/`false` 写入，默认 `true`；中文资源页正文曾以 `1`/`0` 描述取值，属文档描述差异，不要据此把整数写入 Boolean 属性。数据下载管控有明确要求时应显式写入；该字段不可更新。
- `ResourceGroupId` 指定工作空间所在资源组，ROS 侧不可更新。官方创建文档区分任务运行使用的 DataWorks 资源组与阿里云资源管理中的资源分组，见[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)；ROS 属性描述未明确映射，传值或比对前按当前资源定义与实际环境核对是哪一种 ID，不要凭字段名互换。资源组应已存在或由同栈对应资源创建；先核对资源组资源类型的输出与依赖，不要假设 Project 能创建资源组。
- `Tags` 在创建时最多 20 个标签；每个列表项使用 `Key` 与 `Value`，`Key` 必填，路径为 `Properties.Tags[].Key` 与 `Properties.Tags[].Value`，不是资源顶层属性。官方属性表标注 `Tags` 列表可更新，但 `Key`、`Value` 子字段标注不可更新；不要据此推断任意合并、增删或原地编辑语义。仅标签差异且资源已属本栈时，按迁移专题核对当前 schema 与变更集后再更新。

## 参数承载与类型

- 用参数承载 Project 属性时，参数 `Type` 按官方属性类型选择：`ProjectIdentifier`、`ProjectName`、`ProjectDescription`、`ResourceGroupId` 为 String；`ProjectMode` 为 integer，用 Number；`DisableDevelopment`、`IsAllowDownload` 为 Boolean；`Tags` 为 list，用 Json。通用参数映射与元数据规则见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 资源 schema 的 `AllowedPattern`、长度与取值范围属于资源侧校验，不等于要求把同样的限制写进 ROS 参数。`ProjectIdentifier` 等属性的参数级 `AllowedPattern`、`AllowedValues` 或长度限制只在调用方明确指定时声明；未指定时参数只按属性类型承载取值，不默认把资源正则复制到参数层，以免收窄调用方允许的输入或写出未要求的参数定义。调用方确需参数级校验时，与资源 schema 用同一约束。
- 整数与布尔属性不要写成字符串：`ProjectMode` 的 `2`/`3` 是整数值；Boolean 属性不要写入 `1`/`0`（`IsAllowDownload` 的文档描述差异见上文）。

## 依赖与输出

- Project 可独立声明；本目录未核实其必须依赖其他 DataWorks 资源。资源组等配套资源各自按 schema 建立真实依赖，不虚构 Project 与 Route 的直接属性关联。
- 工作空间 ID 输出名存在文档差异：提供的 ROS `GetResourceType` 摘要、离线中文摘录与[英文资源定义](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dataworks-project)返回值列表列 `Id`；当前[中文资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)在线返回值表列 `ProjectId`，示例也出现 `ProjectId`。两者均指工作空间 ID。已核对摘要支持 `Id` 时优先采用 `Id`，不照抄示例；既有模板已指定且属性名在已核实返回清单内时保留。摘要未覆盖、与既有模板冲突、目标环境版本差异或部署后输出报错时，查目标环境当前 schema，不凭单一摘录断定唯一名称。
- 其余可用输出包括 `ProjectIdentifier`、`EnvTypes`、`IsDefault`、`ProtectedMode`、`ResidentArea`、`SchedulerMaxRetryTimes`、`SchedulerRetryInterval`、`TablePrivacyMode`。保护模式、表可见性权限等是只读输出，不是可写属性，不要写进 `Properties` 以期改配；`ProtectedMode` 与 ROS 栈删除保护、资源删除策略的区别见迁移专题。
- 上述返回清单属于创建型 Project；改用只读查询类资源时，其支持的返回属性须另行核对对应官方定义，不互相套用。
- 输出工作空间 ID 时用 `Fn::GetAtt` 读取创建返回的 ID 属性（输出名按上文 `Id`/`ProjectId` 的查询顺序确定），不要用 `Ref` 指向资源自身代替 ID，也不要把输入 `ProjectIdentifier` 的回显当作 ID。`Ref` 对 Project 的返回语义未在已核实摘要中给出，依赖前先核对当前 schema。

## 易错边界

- `ProjectIdentifier` 是工作空间名称/标识（必填输入、不可更新），工作空间 ID 是创建后的只读输出，二者语义不同：不要虚构 `ProjectId` 之类未在当前 schema 中确认的输入属性，也不要把工作空间 ID 或其他资源的输出当作 `ProjectIdentifier` 输入；下游引用按名称/标识与 ID 各自语义传参，不互换。
- `ProjectIdentifier` 的引用目标应是承载工作空间标识取值的参数或字面量：模板中同时存在显示名、工作空间 ID 或其他业务参数时，按调用方明确的绑定关系选择，不按参数名相似度推断。调用方改用新输入后，未被引用的旧标识参数可以保留，其存在不改变 `ProjectIdentifier` 的取值来源。
- 不要把 `ProjectDescription` 的 80 上限当作显示名或标识上限，也不要依据文字描述放宽 `ProjectIdentifier`。
- 不要把创建专题的字段说明当作接管已有空间的依据；声明 Project 不等于导入或接管。
- Project 的返回清单不含 Route 的 `RouteId`、`ResourceId`，可写属性也不含 Route 的 `DestinationCidr`、`NetworkId`、`DwResourceGroupId`；不要跨资源套用输出名或输入字段。
- 不要把“仅 `ProjectIdentifier` 必填”当作所有部署形态的完整校验白名单：`GetResourceType` 摘要提示其他部署模式可能存在条件必选项。常规创建路径按属性表只写已确认字段；仅在采用非默认部署形态或创建报必填属性缺失时，查[当前资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)补齐，不预先猜测或补写未确认字段。

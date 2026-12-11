# 创建 DataWorks 工作空间

资源定义见[`ALIYUN::DataWorks::Project`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)。

## 何时创建与复用

- 当前栈需要创建并管理 DataWorks 工作空间，或后续配置必须由本栈创建的工作空间承载时，声明 `ALIYUN::DataWorks::Project`。
- 工作空间已由其他流程或模板管理时，不重复创建；需要引用其结果时，由调用方提供已确认的标识。
- 仅需要配置路由而未提出工作空间要求时，不要为了补齐配套资源而创建 Project；是否需要工作空间以业务配置为准。

## 命名与工作空间模式

- `ProjectIdentifier` 是唯一必填属性，ROS `AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_]{2,27}$`：字母开头，总长 3–28，可含字母、数字和下划线。官方文字描述曾称可字母或数字开头，实际校验按 `AllowedPattern` 执行；在参数层复用校验时保持同一正则。官方 schema 标注该字段不可更新，创建前应确定标识。
- `ProjectName` 是显示名，长度 3–28；`ProjectDescription` 最长 80。二者未提供时都会回落到 `ProjectIdentifier`，不要把两个长度约束混用。
- `ProjectMode` 允许 `2` 与 `3`：官方资源定义标注 `2` 为简单工作空间模式且为默认值，`3` 为标准工作空间模式。业务指定模式时应显式写入，即使等于默认值；未指定时不为了“显式”而添加可选字段。

## 权限、归属与标签

- `DisableDevelopment` 控制 Development 角色：`false` 为启用且是官方默认值，`true` 为禁用。只有业务要求控制该行为时才写入。
- `IsAllowDownload` 控制 DataStudio 查询结果是否允许下载：`true` 允许，`false` 不允许，官方默认值为 `true`。数据下载管控有明确要求时应显式写入。
- `ResourceGroupId` 指定工作空间所在资源组。资源组应已存在或由同栈对应资源创建；先核对资源组资源类型的输出与依赖，不要假设 Project 能创建资源组。
- `Tags` 最多 20 个标签；每个列表项使用 `Key` 与 `Value`，`Key` 必填，路径为 `Properties.Tags[].Key` 与 `Properties.Tags[].Value`，不是资源顶层属性。官方 schema 标注 `Tags` 可更新，具体更新语义以资源定义为准。

## 依赖与输出

- Project 可独立声明；本目录未核实其必须依赖其他 DataWorks 资源。
- 工作空间 ID 的输出名存在资料差异：官方中文资源页返回值表列出 `ProjectId`，离线 ROS `GetResourceType` 摘要列出 `Id`。模板已明确指定 `Fn::GetAtt` 表达式时逐字使用；未指定且必须输出 ID 时，先查当前 schema，不要二选一臆测。
- 离线 ROS 摘要还列出 `EnvTypes`、`IsDefault`、`ProjectIdentifier`、`ProtectedMode`、`ResidentArea`、`SchedulerMaxRetryTimes`、`SchedulerRetryInterval`、`TablePrivacyMode`。使用前仍以当前 schema 为准。
- `Ref` 对 Project 的返回语义未在已核实摘要中给出；需要引用 ID 时优先核对 `Fn::GetAtt` 输出，或先查询 schema。

## 易错边界

- 不要虚构 `ProjectId` 之类未在当前 schema 中确认的输入属性；工作空间 ID 是输出能力，不是创建 Project 的必填输入。
- 不要把 `ProjectDescription` 的 80 上限当作显示名或标识上限，也不要依据文字描述放宽 `ProjectIdentifier`。

## 官方资料

- [`ALIYUN::DataWorks::Project` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)

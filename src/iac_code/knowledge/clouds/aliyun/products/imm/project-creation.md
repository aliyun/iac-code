# 创建 IMM 项目：类型选型、依赖与复用决策

返回主入口：[智能媒体管理（IMM）](knowledge://clouds/aliyun/products/imm/imm.md)。

本专题说明通过 ROS 创建 IMM 项目时如何选择 `ALIYUN::IMM::Project` 或 `ALIYUN::IMM::Project2`、各自依赖什么，以及容易踩什么坑。字段取值范围、默认值与截断警示见主入口的关键约束；本页只说明这些字段如何影响设计、配置和排查，不重复抄写属性表。

## 何时采用哪种类型

- **沿用用户指定或既有类型**：用户明确写出 `ALIYUN::IMM::Project` 或 `ALIYUN::IMM::Project2` 时逐字保留。两类资源都创建 IMM 项目，但必填属性名和输出属性名不同，改类型会连带改变 `Properties` 与 `Fn::GetAtt`，不能只替换 `Type`。
- **仅需基础项目**：没有数据集配额、项目描述、工作流模板要求时，`ALIYUN::IMM::Project` 的属性集更简单，必填项为 `Project`。
- **需要项目化配置**：需要设置每个数据集或项目的容量边界、`Description`、`TemplateId`，或用户指定该类型时，采用 `ALIYUN::IMM::Project2`，必填项为 `ProjectName`。
- **不要按新旧程度猜类型**：官方 schema 摘录没有给出“旧版/新版必须迁移”的规则。选择依据是用户指定和所需属性集，而不是版本印象或类型名中的数字。

## 数据集配额与工作流模板

- `DatasetMaxBindCount`、`DatasetMaxEntityCount`、`DatasetMaxFileCount`、`DatasetMaxRelationCount`、`DatasetMaxTotalFileSize` 都描述“每个数据集”的上限；`ProjectMaxDatasetCount` 描述项目内数据集总数。规划存储或索引规模时先区分这两层，不要把项目级上限平均到数据集。
- `DatasetMaxTotalFileSize` 的单位是字节，且官方说明“超过上限后无法新增索引”。排查新增索引失败时，应同时核对容量取值、实际文件总量和单位换算。
- `DatasetMaxEntityCount` 与 `DatasetMaxRelationCount` 在官方摘录中标注为 reserved 配置，生效说明不完整。需要调整它们时，先查询 [Project2 官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)，不要把默认值当作可随意调优的承诺。
- 可选配额只在用户要求或确有容量规划时填写；不要为了“显式配置”而主动补默认值。用户明确要求写入某个取值（即使等于默认值）时才写成对应属性。
- `TemplateId` 只是工作流模板 ID，可为空；它不创建模板本体。需要工作流模板时应另行配置对应资源，并核对该资源的官方 schema。
- `Description` 是项目描述，不承载权限、区域或数据处理策略；不要用它替代 `ServiceRole`、`TemplateId` 等专用字段。

## 服务角色与存储依赖

- IMM 可与 OSS、Tablestore 等存储产品结合，但 `ALIYUN::IMM::Project` / `ALIYUN::IMM::Project2` 的作用是创建 IMM 项目；官方摘录未给出创建 OSS Bucket、Tablestore 实例或 RAM 角色的属性。
- `ServiceRole` 用于授予 IMM 访问其他云资源（如 OSS）的权限。`ALIYUN::IMM::Project2` 的官方说明要求把该 RAM 角色授权给 IMM；角色是否存在、是否已授权、能否访问目标存储，需要在模板之外核对。
- **复用已有角色**：把已有角色名填入 `ServiceRole`，并在部署前确认该角色已授权给 IMM 且具备所需访问范围。IMM 资源 schema 不会验证角色存在或策略内容。
- **同栈创建角色或存储**：RAM 角色、OSS、Tablestore 应使用各自资源类型单独创建；不要把角色策略或存储配置写进 IMM 的 `Properties`。若同栈资源存在创建顺序要求，用 ROS 的依赖机制表达，并核对相关资源 schema。
- `ALIYUN::IMM::Project` 的 `ServiceRole` 官方摘录给出了被截断的默认角色名前缀，`ALIYUN::IMM::Project2` 摘录未给出默认值。不要假设两类资源的默认角色名完全相同；需要精确值时分别查询 [Project schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8) 与 [Project2 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)。

## 复用已有项目还是同栈创建

- **同栈创建**：项目生命周期需要随 ROS 栈管理时，用两类资源之一创建；必填项目名属性按类型填写（`Project` 或 `ProjectName`）。
- **复用已有项目**：项目由其他流程或已有栈管理时，本栈不要重复创建；官方资源摘要未给出导入既有项目的属性，具体复用或引用方式需核对官方项目文档。
- 不确定项目是否已存在时，先用产品控制台或 OpenAPI 查询，再决定创建或复用。本目录仅收录上述两种创建型资源；复用场景不要为了引用既有项目而添加创建资源。

## 容易踩的坑

- 属性名混淆：`ALIYUN::IMM::Project` 必填 `Project`，`ALIYUN::IMM::Project2` 必填 `ProjectName`；OpenAPI `CreateProject` 的参数名是 `ProjectName`，不能据此推断 ROS 资源属性名。
- 输出属性一一对应：`Fn::GetAtt` 对 `ALIYUN::IMM::Project` 取 `Project`，对 `ALIYUN::IMM::Project2` 取 `ProjectName`，不得混用；条件化引用见[按条件创建 IMM 项目并引用输出](knowledge://clouds/aliyun/products/imm/project-conditional-output.md)。
- `ProjectName` 完整命名规则在离线摘要中截断（已确认长度 1–128 字符）；不要凭记忆补写字符集规则。
- `DatasetMaxTotalFileSize` 默认值在摘要中截断；显式配置时按官方 Range 约束填写，默认值以官方文档为准。
- 配额语义区分：`DatasetMax*` 针对单个数据集，`ProjectMaxDatasetCount` 针对项目内数据集总数；这些属性仅 `ALIYUN::IMM::Project2` 提供。

## 官方来源

- `ALIYUN::IMM::Project` 资源 schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8>
- `ALIYUN::IMM::Project2` 资源 schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2>
- 产品概述：<https://help.aliyun.com/zh/imm/product-overview/what-is-imm>

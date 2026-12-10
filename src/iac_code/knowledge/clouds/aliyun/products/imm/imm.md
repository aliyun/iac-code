# 智能媒体管理（IMM）

阿里云智能媒体管理（Intelligent Media Management，IMM）与 OSS、Tablestore 等存储产品结合，为云上文档、音视频、图片数据提供一站式数据分析、处理、检索与管理能力。官方产品资料列出的常见能力包括文档格式转换与预览、图片内容识别、人脸检测、二维码检测、人脸搜索，适用于媒资管理、智能网盘、社交应用、图库图床等场景（[产品文档](https://help.aliyun.com/zh/imm/)、[产品概述](https://help.aliyun.com/zh/imm/product-overview/what-is-imm)）。

在 ROS 模板中，IMM 项目是数据集与媒体处理的管理单元。`ALIYUN::IMM::Project` 与 `ALIYUN::IMM::Project2` 都用于创建项目，但属性集和 `Fn::GetAtt` 输出属性不同，不可互换；两类资源的官方摘录均未给出创建 OSS Bucket、Tablestore 实例或 RAM 角色的属性。本页约束仅适用于这两种 ROS 类型，不外推到其他产品或资源类型。

## 项目资源选型

| ROS 类型 | 何时采用 | 关键差异与依赖 |
| --- | --- | --- |
| `ALIYUN::IMM::Project` | 创建基础 IMM 项目：模板只需要项目名，或同时指定服务角色；未要求 `Project2` 专属能力时可选择。 | 必填属性 `Project`（string），可选 `ServiceRole`（string）；`Fn::GetAtt` 输出属性为 `Project`。[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8) |
| `ALIYUN::IMM::Project2` | 需要数据集或项目配额、项目描述、工作流模板 ID，或用户明确指定该类型。 | 必填属性 `ProjectName`（string，长度 1–128）；可选配额、`Description`、`TemplateId`、`ServiceRole`；`Fn::GetAtt` 输出属性为 `ProjectName`。[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2) |

- 用户或既有模板已指定资源类型时逐字沿用：改类型会连带改变 `Properties` 与 `Fn::GetAtt`，不能只替换 `Type`。官方摘录未给出按新旧程度迁移的规则，选择依据是指定类型与所需属性集，而不是类型名中的数字。
- 未指定类型时：需要数据集配额、项目描述或工作流模板 ID，选 `ALIYUN::IMM::Project2`；仅创建项目且希望属性面最小时，可用 `ALIYUN::IMM::Project`。
- 属性名按类型逐项核对：`ALIYUN::IMM::Project` 的必填属性是 `Project`，`ProjectName` 属于 `Project2`；OpenAPI `CreateProject` 的参数名恰为 `ProjectName`，不能据此推断 ROS 属性名、必填性或层级。
- 两类资源的 `ServiceRole` 都用于授予 IMM 访问 OSS 等其他云资源的权限；`Project2` 官方说明要求把该 RAM 角色授权给 IMM。角色、存储与复用已有项目的取舍见[创建 IMM 项目：类型选型、依赖与复用决策](knowledge://clouds/aliyun/products/imm/project-creation.md)。

## 会影响写法与排错的关键约束

以下只列会改变设计、配置或排查结论的字段；这些字段均为 `Resources.<逻辑ID>.Properties` 的直接子字段，官方摘录未显示嵌套对象或列表，遇到疑似嵌套字段先核对对应 schema。完整属性定义以两个官方资源文档为准。

`ALIYUN::IMM::Project`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)）：

- `Project` 为 string、必填，项目名称；官方摘录未给出长度或字符集，不要从 `Project2` 复制约束。
- `ServiceRole` 为 string、可选，授予 IMM 访问 OSS 等其他云资源的权限；默认角色名摘录截断（可见前缀 `AliyunIMMDef`），需要精确值时查询官方 schema。

`ALIYUN::IMM::Project2`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)）：

- `ProjectName` 为 string、必填，长度 1–128；字符集说明摘录截断，本页不把它扩写成完整校验白名单，填写前以官方 schema 为准。
- 每个数据集的容量边界：`DatasetMaxBindCount`（1–10，默认 10）、`DatasetMaxEntityCount`（1–10,000,000,000，默认 10,000,000,000，官方标注 reserved 且说明截断）、`DatasetMaxFileCount`（1–100,000,000，默认 100,000,000）、`DatasetMaxRelationCount`（1–100,000,000,000，默认 100,000,000,000，官方标注 reserved 且说明截断）、`DatasetMaxTotalFileSize`（1–90,000,000,000,000,000，单位字节；超过上限后无法新增索引，默认值摘录截断）。
- 项目级数量边界：`ProjectMaxDatasetCount`（1–1,000,000,000，默认 1,000,000,000）约束项目内数据集总数；`DatasetMax*` 均针对单个数据集，不要与项目级上限互相换算。
- `Description`（string，长度不超过 256）为项目描述；`TemplateId`（string）为工作流模板 ID，可为空，但不创建模板本体。
- `ServiceRole` 为 string、可选，RAM 角色名；官方说明要求将该角色授权给 IMM，角色存在性与授权状态需在模板之外核对。

可选属性只在用户要求或确有配置需要时填写；未填写不表示容量为 0，也不要为了属性齐全而复制默认值。字段说明不完整或来源冲突时，按[核对 IMM 字段与官方 schema](knowledge://clouds/aliyun/products/imm/schema-lookup.md)查询与处置。

## 条件创建与输出引用

资源按条件创建时，引用它的输出应使用同一个 `Condition`，避免条件不成立时输出指向未创建的资源；`Fn::GetAtt` 只能取已声明资源的合法输出属性（两类资源分别为 `Project` 与 `ProjectName`）。条件位置、引用目标与最短局部片段见[按条件创建 IMM 项目并引用输出](knowledge://clouds/aliyun/products/imm/project-conditional-output.md)。

## 官方资料

- IMM 产品文档：<https://help.aliyun.com/zh/imm/>
- 什么是智能媒体管理：<https://help.aliyun.com/zh/imm/product-overview/what-is-imm>
- `ALIYUN::IMM::Project` 官方 schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8>
- `ALIYUN::IMM::Project2` 官方 schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2>

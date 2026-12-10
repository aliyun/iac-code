# 智能媒体管理（IMM）

阿里云智能媒体管理（Intelligent Media Management，IMM）与对象存储（OSS）、表格存储（Tablestore）等存储产品无缝结合，为云上文档、音视频、图片等数据提供一站式分析、处理、检索与管理能力，常见能力包括文档格式转换及预览、图片内容识别、人脸检测、人脸搜索、二维码检测，适合媒资管理、智能网盘、社交应用、图库图床等场景（[什么是智能媒体管理](https://help.aliyun.com/zh/imm/product-overview/what-is-imm)、[产品文档首页](https://help.aliyun.com/zh/imm/)）。

ROS 编排的核心对象是 IMM 项目（Project）：数据集与媒体处理的管理单元，先创建项目，再在其下绑定数据集并开展处理流程。项目资源有两种类型 `ALIYUN::IMM::Project` 与 `ALIYUN::IMM::Project2`，属性集与输出属性不同，不可互换。若项目已由其他栈或控制台管理，不要在新栈中重复声明同名项目资源，把已有项目名作为 `String` 参数传给需要它的下游配置即可；同栈新建项目的选型与配置判断见[创建与配置 IMM 项目](knowledge://clouds/aliyun/products/imm/create-project.md)。

## 核心选型：两种项目资源类型

两种类型都用于创建 IMM 项目。调用方或既有模板明确指定类型时逐字采用，不互相替代；维护既有模板时不改动资源类型与属性名。未指定类型时：需要在项目上配置数据集配额、项目描述或工作流模板，选 `ALIYUN::IMM::Project2`；否则可用属性集更简单的 `ALIYUN::IMM::Project`。

### ALIYUN::IMM::Project

- 用途：以最小配置创建 IMM 项目；仅需项目本身，不需要数据集配额、项目描述或工作流模板时选用。
- 必填属性 `Project`（string，项目名称），注意不是 `ProjectName`；可选属性仅 `ServiceRole`，指定授予 IMM 访问 OSS 等其他云资源权限的 RAM 服务角色。
- `Fn::GetAtt` 可用输出属性：`Project`。
- 完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)；创建方式、命名依据与授权前提见[创建与配置 IMM 项目](knowledge://clouds/aliyun/products/imm/create-project.md)。

### ALIYUN::IMM::Project2

- 用途：创建 IMM 项目，并支持数据集/项目配额（`DatasetMax*`、`ProjectMaxDatasetCount`）、项目描述 `Description`、工作流模板 `TemplateId` 与 `ServiceRole`；需要这些能力时选用该类型。
- 必填属性 `ProjectName`（string，项目名称），长度 1–128 个字符；完整字符集规则在官方摘录中被截断，以官方 schema 为准。
- `Fn::GetAtt` 可用输出属性：`ProjectName`。
- 完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)；配额取值、默认值、预留配置与工作流/角色依赖见[创建与配置 IMM 项目](knowledge://clouds/aliyun/products/imm/create-project.md)。

## 关键约束与易错边界

- 项目名属性不通用：`Project` 属于 `ALIYUN::IMM::Project`，`ProjectName` 属于 `ALIYUN::IMM::Project2`；IMM OpenAPI `CreateProject` 的参数名恰为 `ProjectName`，最易混淆。不得凭 OpenAPI/SDK 参数名推断 ROS 属性名、必填性或层级，一律以资源 schema 为准。
- 配额属性（`DatasetMax*`、`ProjectMaxDatasetCount`）与 `Description`、`TemplateId` 仅属于 `ALIYUN::IMM::Project2`，写入 `ALIYUN::IMM::Project` 会导致属性校验失败。配额均为有官方取值范围的整数，其中元数据类配额 `DatasetMaxEntityCount`、`DatasetMaxRelationCount` 被官方标注为预留（reserved）配置，未经官方确认不要填写或依赖其行为。
- 配额分两级同时生效：`DatasetMax*` 约束项目下每个数据集的容量，`ProjectMaxDatasetCount` 约束项目内数据集总数；文件总大小超过 `DatasetMaxTotalFileSize` 上限后无法新增索引，排查索引新增失败时先核对该配额（取值与默认值见专题）。
- 处理 OSS 等存储中的数据依赖已授予 IMM 的 RAM 角色，两种类型都通过可选属性 `ServiceRole` 提供该能力；角色存在性与授权状态需在云端确认，模板离线校验不覆盖，配置判断见专题。
- 本页与专题未覆盖或标注截断的约束（命名字符集、默认角色名、部分默认值、预留配置生效说明），查询官方资源 schema 或 ROS `GetResourceType`：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`。`ResourceType` 按完整类型名逐字传入，两种类型名仅差一个字符，先自查拼写与大小写；仍无法确认时如实标注未核实，不臆测填写，也不把工具临时故障当作属性不受支持的依据。
- 以上约束仅适用于这两种资源类型，用于模板设计与离线核对，不代表云端资源库存、RAM 授权状态或部署结果已验证。

## 输出与条件创建

导出项目标识的 `Ref` / `Fn::GetAtt` 目标规则，以及按环境条件创建项目并配套条件化输出的做法，见[导出项目标识与条件创建](knowledge://clouds/aliyun/products/imm/export-project-id.md)。

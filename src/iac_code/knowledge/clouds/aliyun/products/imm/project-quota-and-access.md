# 配置项目容量配额与访问授权

配额、描述与工作流模板属性仅属于 `ALIYUN::IMM::Project2`；`ALIYUN::IMM::Project` 仅有 `ServiceRole` 可选。类型选型见[选择项目资源类型](knowledge://clouds/aliyun/products/imm/project-type-selection.md)。

## 何时采用

- 需要限制项目内数据集数量、单个数据集的文件数、绑定数或文件总大小时，在 `ALIYUN::IMM::Project2` 上配置配额；服务默认值普遍很大，业务没有收紧限额的需求时无需显式填写。
- IMM 需要访问 OSS 等其他云资源时，配置 `ServiceRole` 并完成 RAM 授权。

## 容量配额（ALIYUN::IMM::Project2）

`DatasetMax*` 约束项目下每个数据集的容量，`ProjectMaxDatasetCount` 约束项目内数据集总数：前者限制单个数据集，后者限制项目规模。以下范围与默认值来自离线 `GetResourceType` 摘录，完整定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)；超出范围的取值会被资源 schema 拒绝。

- **项目规模**：`ProjectMaxDatasetCount` 限制项目内数据集总数，范围 1–1000000000，默认 1000000000。
- **单数据集规模**：`DatasetMaxFileCount` 限制文件数（1–100000000，默认 100000000）；`DatasetMaxBindCount` 限制绑定数（1–10，默认 10）。
- **文件总大小**：`DatasetMaxTotalFileSize` 单位字节，范围 1–90000000000000000；超过上限后无法新增索引，排查“索引加不进去/不再增长”时先核对此配额，容量规划需为后续数据留出余量。默认值在离线摘录中被截断（可见前缀 `9000`），精确默认值查官方定义，不要臆测。
- **预留配置，谨慎使用**：`DatasetMaxEntityCount`（每数据集最大元数据实体数，1–10000000000，默认 10000000000）与 `DatasetMaxRelationCount`（每数据集最大元数据关系数，1–100000000000，默认 100000000000）官方标注为预留（reserved），生效说明在摘录中被截断；未经官方确认不要填写或依赖其行为。
- **项目描述**：`Description` 长度不超过 256 个字符。

## 访问授权（ServiceRole）

- 两种类型的 `ServiceRole` 都用于授予 IMM 访问 OSS 等其他云资源的权限；仅创建项目、不涉及其他云资源访问时可不填写。`ALIYUN::IMM::Project2` 要求将 RAM 角色授予 IMM 服务，授权细节摘录被截断，见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)。
- `ALIYUN::IMM::Project` 的 `ServiceRole` 默认为服务默认角色；离线摘录仅可见名称前缀 `AliyunIMMDef`（被截断），需要精确角色名时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)，不要凭记忆补写。
- 部署前提：RAM 角色须已存在并对目标资源（如 OSS Bucket）授权。角色存在性与授权状态不属于离线模板校验范围，授权缺失会在运行期表现为访问失败，模板解析发现不了。
- 典型依赖：OSS 存放原始文档、图片与音视频，IMM 项目负责处理与检索；与表格存储（Tablestore）结合的场景见[产品主页](https://help.aliyun.com/zh/imm/)。

## 工作流模板（TemplateId）

`ALIYUN::IMM::Project2` 的可选属性，取值为工作流模板 ID，可留空；需要绑定既有工作流模板时填写。摘录未给出模板的创建与取值规则，需要时查 IMM 产品文档，不凭记忆推断。

## 容易踩的坑

- 把配额、`Description` 或 `TemplateId` 写进 `ALIYUN::IMM::Project`——该类型没有这些属性。
- `DatasetMaxTotalFileSize` 限制的是字节总量而非文件个数，文件个数由 `DatasetMaxFileCount` 控制，两者不要混淆。
- 把预留（reserved）配置当作已生效能力来设计容量，或把截断的默认值当作精确值使用。
- 只填 `ServiceRole` 而未确认 RAM 角色存在与授权，导致运行期访问 OSS 失败。

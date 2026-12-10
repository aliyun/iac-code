# 选择项目资源类型（Project 与 Project2）

## 何时采用

`ALIYUN::IMM::Project` 与 `ALIYUN::IMM::Project2` 都用于创建 IMM 项目，按需要的能力选型：

- 需要数据集配额、项目描述或工作流模板配置时，选 `ALIYUN::IMM::Project2`。
- 只需创建项目并导出项目标识、不需要上述能力时，可用属性集更小的 `ALIYUN::IMM::Project`。
- 调用方或既有模板已明确指定资源类型时逐字沿用，维护既有模板时不改动资源类型与属性名，不互相替代。

## 两类资源的关键差异

- 必填项目名属性：`ALIYUN::IMM::Project` 用 `Project`（string）；`ALIYUN::IMM::Project2` 用 `ProjectName`（string）。
- `Fn::GetAtt` 可用输出属性：`ALIYUN::IMM::Project` 为 `Project`；`ALIYUN::IMM::Project2` 为 `ProjectName`。两类资源都以项目名为必填输入并将其输出，项目名是跨模板引用的标识。
- `ServiceRole` 两者均提供，用于授予 IMM 访问其他云资源（如 OSS）的权限，授权前提见[配置项目容量配额与访问授权](knowledge://clouds/aliyun/products/imm/project-quota-and-access.md)。
- 仅 `ALIYUN::IMM::Project2` 提供：数据集与项目配额（`DatasetMax*`、`ProjectMaxDatasetCount`）、项目描述 `Description`、工作流模板 `TemplateId`；配置判断见[配置项目容量配额与访问授权](knowledge://clouds/aliyun/products/imm/project-quota-and-access.md)。

字段定义见官方资源文档：[ALIYUN::IMM::Project](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)、[ALIYUN::IMM::Project2](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)。

## 命名约束

- `ALIYUN::IMM::Project2` 的 `ProjectName`：长度 1–128 个字符；允许字符集在离线摘录中仅见开头 “only letter…”（可含字母），完整规则被截断，只作常见示例，使用前以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)为准，不要把摘录当作完整字符白名单。
- `ALIYUN::IMM::Project` 的 `Project`：string 项目名；摘录未给出长度与字符规则，需要精确规则时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)，不据摘录推断。

## 字段存疑时如何核对

对属性名、必填性、层级或本页未覆盖的约束存疑时，按以下顺序核对，不臆测填写：

1. 本知识库主入口与同目录专题中已核对的字段与约束。
2. 官方资源文档（见上文链接）。
3. 在线资源 schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`。
4. 仍无法确认时，如实标注未核实项，不凭记忆补写。

离线处置：schema 或元数据端点临时不可用时，短暂等待后对同一调用重试一次；仍失败则如实报告临时故障并使用已核对的离线字段继续，待复核项明确标注，不得据此认定 API 或属性不受支持。文档检索因网络原因不可用时，不要反复重试网络搜索，改用随任务提供的离线官方摘录。

## 容易踩的坑

- IMM OpenAPI `CreateProject` 的参数名恰为 `ProjectName`，但 `ALIYUN::IMM::Project` 的 ROS 必填属性是 `Project`，不是 `ProjectName`。不得凭 API/SDK 参数名推断 ROS 属性名、必填性或层级，一律以资源文档或 `GetResourceType` 为准；涉及嵌套字段时以官方 schema 的完整属性路径为准，区分 `Properties`、配置对象与列表项。
- 把某一类型的属性名或输出属性套用到另一类型，会在模板校验时失败；逐项对照时按资源类型分别核对。

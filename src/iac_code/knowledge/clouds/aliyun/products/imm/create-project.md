# 创建与配置 IMM 项目

返回产品主入口：[智能媒体管理（IMM）](knowledge://clouds/aliyun/products/imm/imm.md)。类型选型与关键约束见主入口，本页只覆盖创建与配置的操作判断。

## 何时采用

- **同栈创建**：新环境需要独立的 IMM 项目时，在栈内声明项目资源，显式写出 `Properties` 对象并写全必填属性，再通过 `Outputs` 导出项目名供下游资源或跨栈引用（见[导出项目标识与条件创建](knowledge://clouds/aliyun/products/imm/export-project-id.md)）。
- **复用已有项目**：项目已存在且在用时，不要在新栈中重复声明项目资源；将已有项目名作为 `String` 参数传给需要它的资源，避免重复创建或命名冲突。
- 可选属性仅在确有配置需要时填写，不主动补齐默认值；需求明确指定的取值即使等于服务默认值，也要显式写入对应属性。

## 最小创建片段

以下为最短局部示意（非完整模板），占位符须替换为调用方实际指定的逻辑 ID 与参数名：

```json
{
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::IMM::Project",
      "Properties": { "Project": { "Ref": "<项目名参数>" } }
    }
  }
}
```

- `<项目名参数>` 须已在 `Parameters` 中声明（`Type` 为 `String`），取值由调用方提供。
- 改用 `ALIYUN::IMM::Project2` 时，必填属性改为 `"ProjectName": { "Ref": "<项目名参数>" }`；两种类型的必填属性名与输出属性不得混用（见主入口）。
- 导出项目标识与按条件创建的做法见[导出项目标识与条件创建](knowledge://clouds/aliyun/products/imm/export-project-id.md)。

## 命名与项目名

- `ALIYUN::IMM::Project2` 的 `ProjectName`：长度 1–128 个字符；允许字符规则在官方摘录中被截断（仅可见字母相关的开头部分），只是常见示例，不是完整字符白名单，使用前以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)为准。
- `ALIYUN::IMM::Project` 的 `Project`：官方摘要未给出长度或字符集细则，命名规则以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)为准，不要类比 `ALIYUN::IMM::Project2` 的规则推断。

## 配置数据集配额与项目规模

只有 `ALIYUN::IMM::Project2` 提供下列可选 integer 属性；未填写时按服务默认值生效，需要收紧或调整时才显式写入。配额分两级：`DatasetMax*` 约束项目下每个数据集，`ProjectMaxDatasetCount` 约束项目内数据集总数，按业务规模收紧对应上限，而不是全部照抄默认值。取值依据官方资源 schema 与随任务提供的离线 `GetResourceType` 摘录（[ALIYUN::IMM::Project2 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)）：

- `ProjectMaxDatasetCount`：项目内最大数据集数，取值 1–1000000000，默认 1000000000（默认几乎不收紧）。
- `DatasetMaxFileCount`：每个数据集最大文件数，取值 1–100000000，默认 100000000。
- `DatasetMaxBindCount`：每个数据集最大绑定数，取值 1–10，默认 10。
- `DatasetMaxTotalFileSize`：每个数据集文件总大小上限，单位字节，取值 1–90000000000000000。默认值在离线摘录中被截断（仅可见前缀 `9000`），依赖默认值前向官方 schema 确认，不要凭前缀补写。

**预留配置不要依赖**：`DatasetMaxEntityCount`（每个数据集最大元数据实体数，取值 1–10000000000，默认 10000000000）与 `DatasetMaxRelationCount`（每个数据集最大元数据关系数，取值 1–100000000000，默认 100000000000）被官方标注为预留（reserved）配置，生效说明在摘录中不完整；未经官方确认不要填写或依赖其行为，schema 中存在字段不等于可用能力。

上述范围与默认值来自官方 schema 的离线摘录；完整定义与后续变更以该 schema（`GetResourceType`）为准，不要把本页数值当作独立校验白名单。

## 描述与工作流模板

- `Description`：项目描述，长度不超过 256 个字符。
- `TemplateId`：工作流模板 ID，可留空；仅在需要项目按预定义工作流处理媒体时填入已有工作流模板的 ID，填写时模板须已存在且 ID 有效，留空与不填的语义以官方 schema 为准。工作流模板本身的创建与管理属于 IMM 产品能力，不在这两种项目资源的属性范围内，入口见[智能媒体管理产品文档](https://help.aliyun.com/zh/imm/)。

## 授权 IMM 访问其他云资源

IMM 项目处理 OSS 等存储中的数据时，IMM 服务需要获得访问相应云资源的权限。两种类型都提供可选属性 `ServiceRole`，用于指定授予 IMM 的 RAM 服务角色（[Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8)、[Project2 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2)）。

- `ServiceRole` 填写 RAM 角色名称，且须将该角色授予 IMM，IMM 才能访问其他云资源（如 OSS）；`ALIYUN::IMM::Project2` 的该属性说明在离线摘要中被截断，细节以官方资源文档为准。
- 不填写时使用服务默认角色：`ALIYUN::IMM::Project` 的离线摘要仅可见默认值前缀 `AliyunIMMDef`（文本被截断），精确默认角色名需查官方文档，不要凭记忆补写。
- 指定自定义角色时，角色须已存在并完成对 IMM 的授权；角色的存在性、信任策略与授权状态不属于模板离线校验能确认的范围，部署前需在 RAM 侧核实。模板校验通过不代表权限已就绪。

## 易错边界

- `ProjectName`、配额属性、`Description`、`TemplateId` 仅属于 `ALIYUN::IMM::Project2`；`ALIYUN::IMM::Project` 只有 `Project` 与 `ServiceRole` 两个属性，不得把某一类型的属性名套用到另一类型。
- 属性层级以官方 schema 为准：上述属性均为 `Properties` 的直接子字段（完整路径 `Resources.<逻辑ID>.Properties.<属性名>`），官方摘要未给出嵌套配置对象；涉及嵌套字段时写明所属资源与完整属性路径，不得凭字段名或 API 参数名推断层级。
- 摘录截断项（命名字符集、默认角色名、`DatasetMaxTotalFileSize` 默认值、预留配置生效说明）按主入口的查询入口向官方 schema 核实，未确认项使用前如实标注，不得把截断文本当作完整取值或校验白名单。

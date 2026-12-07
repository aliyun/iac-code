# 函数工作流 FnF ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/fnf/fnf.md`。适用于编写与复核阿里云 ROS 原生模板（`ROSTemplateFormatVersion` 为 `"2015-09-01"`）中的函数工作流 FnF 资源，覆盖 `ALIYUN::FNF::Flow`（创建流程）与 `DATASOURCE::FNF::Flow`（按名称查询已有流程）。属性名、类型、枚举与输出属性以官方资源文档及 GetResourceType 属性摘要（离线提供）为准，来源链接见文末。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

导航：资源关系与典型场景 → 属性约束 → 前置依赖与易错差异 → 通用模板编写规则 → 最小可复核示例 → 必要校验与边界 → 未覆盖项与官方来源。

## 资源关系与典型场景

| 类型 | 用途 | 必填属性 | 标识输出 |
| --- | --- | --- | --- |
| `ALIYUN::FNF::Flow` | 声明并创建流程定义 | `Name`、`Definition` | `Id` |
| `DATASOURCE::FNF::Flow` | 按名称查询已有流程，只读，不创建、不修改 | `FlowName` | `FlowId` |

- 数据源的查询目标必须已存在于同一阿里云账号、同一地域；名称不存在时查询无法得到结果。
- `FlowName` 的常见取值方式：直接写流程名称字符串；`Ref` 引用已声明的 String 参数（查询栈外已有流程）；或 `Fn::GetAtt` 获取本栈已声明 `ALIYUN::FNF::Flow` 的 `Name` 输出（查询本栈创建的流程）。
- 典型场景：同一模板中用 `ALIYUN::FNF::Flow` 声明新流程，同时用 `DATASOURCE::FNF::Flow` 按名称查询另一已有流程，并在 `Outputs` 中引用流程标识与数据源查询结果作为可验证输出。新建流程的标识直接使用该资源的 `Fn::GetAtt` 输出即可，无需为它再建数据源。
- 先创建后查询的排序：经数据源查询同模板新建的流程时，让 `FlowName` 通过 `Fn::GetAtt` 引用该流程资源的 `Name` 输出，借助引用建立资源间依赖（ROS 通用机制），确保创建完成后再查询；也可显式声明 `DependsOn`。仅引用同一个参数不会在两个资源之间建立依赖。

## ALIYUN::FNF::Flow 属性约束

属性均直接位于 `Resources.<逻辑ID>.Properties` 下，类型为 String，无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `Definition` | String | 是 | 遵循 FDL（Flow Definition Language）语法标准的流程定义；可直接 `Ref` 一个 String 参数传入 FDL 文本；FDL 语法细节离线摘要未包含，按 FnF 官方 FDL 文档填写 |
| `Name` | String | 是 | 流程名称；同一地域内唯一；创建后不可修改；完整命名规则（长度、字符集）见官方文档 |
| `Description` | String | 否 | 流程描述 |
| `ExecutionMode` | String | 否 | 执行模式；枚举 `Express`、`Standard`；默认值与两种模式的能力差异以官方文档为准 |
| `ExternalStorageLocation` | String | 否 | 流程的外部存储位置；取值格式及与 `ExecutionMode` 的组合约束离线摘要未给出，需要时查官方文档 |
| `RequestId` | String | 否 | 指定本次请求的 Request ID；不指定时系统随机生成；一般无需填写 |
| `RoleArn` | String | 否 | 流程执行时扮演角色（AssumeRole）所需的 RAM 角色 ARN；见「前置依赖与易错差异」 |

可用输出属性（`Fn::GetAtt`）：`CreatedTime`、`Id`、`LastModifiedTime`、`Name`。

## DATASOURCE::FNF::Flow 属性约束

属性均直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `FlowName` | String | 是 | 待查询的已有流程名称；同一阿里云账号同一地域内唯一 |
| `RefreshOptions` | String | 否 | 栈更新时数据源资源的刷新策略；枚举 `Always`、`Never`；`Never` 表示栈更新时不刷新该数据源资源；默认值与 `Always` 的完整语义离线摘要未给出，不主动补齐 |

可用输出属性（`Fn::GetAtt`）：`CreateTime`、`Definition`、`Description`、`FlowId`、`FlowName`、`LastModifiedTime`、`RoleArn`、`Type`。可用 `Definition`、`RoleArn` 等输出核对已有流程的配置。

## 前置依赖与易错差异

- 角色授权前置：`RoleArn` 提供流程执行时扮演角色（assume role）所需的资源描述信息，即 RAM 角色 ARN。当流程定义需要调用其他云资源时，应预先准备允许 FnF 服务扮演、并授予相应权限的 RAM 角色；角色及其授权是流程执行的前置条件。模板只负责传入 ARN，角色是否存在、授权是否充分须另行确认，模板校验不覆盖这一点。ROS 属性层面 `RoleArn` 为可选：仅在用户明确要求或流程功能依赖时填写，不主动补齐。
- 输出属性名两套体系不可互换：资源侧用 `Id`、`CreatedTime`、`Name`；数据源侧用 `FlowId`、`CreateTime`、`FlowName`（拼写不同）。`Fn::GetAtt` 的属性名必须与目标资源类型的可用输出列表逐一核对。
- 数据源输出含 `Type`，但不含 `ExecutionMode`；不得对数据源使用 `Fn::GetAtt` 取 `ExecutionMode`。
- `ALIYUN::FNF::Flow` 的官方属性摘要不含 `Type`、`EnvVars`；`Definition` 按官方摘要为 String（FDL 文本），不要凭记忆改写为 Json 对象属性。不得凭 FnF CreateFlow API/SDK 参数名推断 ROS 属性、输出或嵌套层级；需要确认时查询 ROS `GetResourceType`（`ResourceType=ALIYUN::FNF::Flow`）。
- `Name` 创建后不可修改：模板更新时保持原名，不要试图通过更新改名。

## 通用模板编写规则

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的名称均为可替换占位符。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：只能获取已声明资源的合法属性，形式为 `{"Fn::GetAtt": ["<资源逻辑ID>", "<输出属性>"]}`，第一个元素必须是已声明资源的逻辑 ID；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，以上两条规则相互独立，不得合并。
- 属性补齐边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（如 `ExecutionMode`、`RoleArn`、`RefreshOptions`）可以介绍，但仅在用户要求或满足启用条件时写入。
- 用户用文字明确指定的执行模式、版本或规格必须落实到对应 ROS 属性并显式写入，即使等于服务默认值。
- 参数元数据逐项落实：用户明确指定的参数类型、`AllowedValues` 的取值与顺序、默认值及约束字段，按原样写入 `Parameters` 下对应参数定义，不得重排、增删或替换为自拟取值；未指定的可选元数据不主动补齐。
- 每个资源显式写出 `Properties` 对象。
- 条件开关：需要按参数决定是否创建或查询时，用 `Conditions` 中的 `Fn::Equals` 比较参数取值，并在资源与输出上设置对应的 `Condition`；条件名必须已在 `Conditions` 中声明；条件名、操作数顺序与取值按用户要求逐字落实。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按任务明确指定的字段和值填写。
- 任务必需但本页未覆盖或无法确认的字段，应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；仍无法确认时在交付说明中如实标注，不虚构参数值或部署结论。
- 本页资源约束仅适用于上述两个资源类型，不据此删除模板中既有的其他资源；用户指定保留的命名与未授权改动的部分必须原样保留。

## 最小可复核示例

以下为「声明流程＋按名称查询已有流程＋Outputs 引用双标识」的通用结构示例：逻辑 ID 与参数名均为可替换占位符，用户明确指定命名时按上文规则逐字保留。仅列出必填属性，不主动补齐可选属性；`Definition` 的实际值须按官方 FDL 文档填写。示例可通过 JSON 解析与下文离线校验。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "FlowNameParam": { "Type": "String" },
    "FlowDefinitionParam": { "Type": "String" },
    "ExistingFlowNameParam": { "Type": "String" }
  },
  "Resources": {
    "MyFlow": {
      "Type": "ALIYUN::FNF::Flow",
      "Properties": {
        "Name": { "Ref": "FlowNameParam" },
        "Definition": { "Ref": "FlowDefinitionParam" }
      }
    },
    "ExistingFlowQuery": {
      "Type": "DATASOURCE::FNF::Flow",
      "Properties": {
        "FlowName": { "Ref": "ExistingFlowNameParam" }
      }
    }
  },
  "Outputs": {
    "CreatedFlowId": { "Value": { "Fn::GetAtt": ["MyFlow", "Id"] } },
    "QueriedFlowId": { "Value": { "Fn::GetAtt": ["ExistingFlowQuery", "FlowId"] } },
    "QueriedDefinition": { "Value": { "Fn::GetAtt": ["ExistingFlowQuery", "Definition"] } }
  }
}
```

输出说明：`CreatedFlowId` 引用所创建流程的 `Id`；`QueriedFlowId`、`QueriedDefinition` 引用数据源查询结果，可作为交付复核的可验证输出。常见变体：

- 查询同模板新建的流程：将数据源 `FlowName` 改为 `{"Fn::GetAtt": ["MyFlow", "Name"]}`，建立先创建后查询的依赖（或显式 `DependsOn`）。
- 仅查询栈外已有流程：可去掉流程资源，只保留数据源。
- 其他查询结果（如 `RoleArn`、`Type`）可在 `Outputs` 中通过 `Fn::GetAtt` 数据源的对应输出属性按需补充。

## 必要校验与边界

- 离线校验（必做）：模板可被 JSON/YAML 解析；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源类型存在于官方目录；必填属性齐全（`ALIYUN::FNF::Flow`：`Name`、`Definition`；`DATASOURCE::FNF::Flow`：`FlowName`）；枚举取值合法（`ExecutionMode` 取 `Express`/`Standard`，`RefreshOptions` 取 `Always`/`Never`）；每个 `Ref`/`Fn::GetAtt` 目标已声明且属性名在对应类型的输出列表中；使用的 `Condition` 均已声明；用户指定的逻辑 ID、参数名、参数元数据（含 `AllowedValues` 的取值与顺序）与引用表达式逐字保留并逐项核对。
- 字段查询顺序：先查本页与离线官方摘要；未覆盖字段再调用 ROS `GetResourceType` 元数据或官方文档检索。
- 在线校验：ROS `ValidateTemplate` 可确认模板通过云端校验，前提是 ROS API 元数据与网络可用。遇到元数据临时不可用或 DNS 解析失败时，短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，说明仅完成离线结构校验，改用离线知识继续，不得把临时不可用当作 API 不受支持；在线校验不可用时不得宣称已通过。
- 边界：离线校验通过仅证明模板结构与引用正确，不代表流程存在性、角色权限、服务开通、部署或运行时健康已验证；不得据此宣称部署成功。

## 未覆盖项与查询时机

以下内容离线摘要未完整给出，涉及时应查询官方资源文档或 ROS `GetResourceType`，无法确认时在交付中说明：

- `Name` 的完整命名规则（长度、字符集）。
- FDL 语法细节（FnF 官方 FDL 文档）。
- `ExecutionMode` 的默认值与两种模式的能力差异。
- `ExternalStorageLocation` 的取值格式，及其与 `ExecutionMode` 是否存在组合约束。
- `RefreshOptions` 的默认值与取值 `Always` 的完整语义。
- `RoleArn` 对应角色的信任策略与授权细节（查 FnF 官方文档）。

## 官方来源

- `ALIYUN::FNF::Flow`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow#concept-xsc-jmm-4fb
- `DATASOURCE::FNF::Flow`：https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow

URL 仅记录出处，不需要网络访问；未覆盖细节以官方文档与 `GetResourceType` 实时返回为准。
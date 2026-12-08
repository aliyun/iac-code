# 云效 DEVOPS ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/devops/devops.md`。

适用范围：在阿里云 ROS 模板中编排云效 DEVOPS 资源（`ALIYUN::DEVOPS::Pipeline`、`ALIYUN::DEVOPS::HostGroup`）的模板生成与离线校验，覆盖资源用途、必填/可选属性、依赖与引用方式、条件约束与可导出输出。字段、类型、枚举与输出属性逐项依据官方 ROS 资源文档的离线核实摘要（`GetResourceType`，见文末官方来源）；摘要未覆盖的字段与版本差异以目标官方 schema 为准。本页仅支撑模板生成与离线校验，不证明云端库存、权限、部署结果或运行时健康已验证。

## 导航

- 通用 ROS 模板写法（常用函数、`DependsOn`、条件部署、Outputs Label 等）：`knowledge://clouds/aliyun/products/ros/ros-template.md`
- 模板参数元数据规范（`AssociationProperty`、Label、参数分组）：`knowledge://clouds/aliyun/products/ros/template-parameters.md`
- 快速定位：资源概览与关系 → 资源字段 → 典型场景 → 引用、命名与条件规则 → 模板编写通用约束 → 查询顺序与重试 → 必要校验 → 官方来源

## 资源概览与关系

| 资源类型 | 用途 | 必填属性（`Properties` 下） | `Fn::GetAtt` 可用输出 |
| --- | --- | --- | --- |
| `ALIYUN::DEVOPS::Pipeline` | 创建云效流水线 | `Content`、`Name`、`OrganizationId` | `PipelineId` |
| `ALIYUN::DEVOPS::HostGroup` | 创建云效主机组（部署目标主机集合），供流水线主机部署使用 | `Name`、`OrganizationId`、`ServiceConnectionId` | `HostGroupId` |

- 两类资源同属一个云效企业：`OrganizationId` 为企业 ID（string），可从云效访问链接中获取；同一模板中声明两者时应指向同一企业，可引用同一参数。
- 已核实的 `Pipeline` 属性中没有直接指向主机组 ID 的属性；“构建后主机部署”的编排写在 `Content` 的 YAML 文本内（云效流水线语法）或云效侧，不得臆造 ROS 层面的跨资源属性引用。
- `ServiceConnectionId` 需由调用方提供已有服务连接；离线资源目录未覆盖创建服务连接的资源类型，如需创建应先查询官方 ROS 资源目录。
- `PipelineId`、`HostGroupId` 可经 `Fn::GetAtt` 写入 `Outputs` 导出，或作为其他已声明资源的输入（须符合目标资源自身 schema 的属性路径与类型）。

## 资源字段

### ALIYUN::DEVOPS::Pipeline

流水线定义（含构建、部署等阶段）以 YAML 文本形式写在 `Content` 中。属性均位于 `Properties` 下，无嵌套配置对象：

| 属性路径 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Properties.Content` | string | 是 | YAML 格式的流水线描述。是字符串属性，不是 ROS 嵌套对象，不要拆成 map/list 结构；可为 YAML 字符串字面量或经 `Ref` 引用 String 参数传入。其内部 YAML 结构属于云效流水线语法，不得据此推断 ROS 层级 |
| `Properties.Name` | string | 是 | 流水线名称 |
| `Properties.OrganizationId` | string | 是 | 企业 ID（enterprise id），可从云效访问链接中获取 |

- 可用输出属性：`PipelineId`，用 `Fn::GetAtt` 获取。
- 离线摘要未列出其他可选属性，也未提供 `Ref` 返回值；需要时先查官方 schema，不得臆造。
- `Content` 内部的阶段/任务语法未在本页核实，写入前必须核对云效流水线 YAML 官方文档，本页不提供固定 YAML 结构。
- 官方文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline

### ALIYUN::DEVOPS::HostGroup

必填属性：

| 属性路径 | 类型 | 说明 |
| --- | --- | --- |
| `Properties.Name` | string | 主机组名称 |
| `Properties.OrganizationId` | string | 企业 ID，含义同 `Pipeline` |
| `Properties.ServiceConnectionId` | integer | 服务连接 ID。注意是整数，不要写成字符串；经参数传入时确保最终解析为整数（如使用 Number 类型参数） |

可选属性（仅在用户要求或条件需要时写入，不主动补默认值）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.AliyunRegion` | string | 阿里云地域 |
| `Properties.EcsLabelKey` | string | ECS 标签键（按标签筛选主机时与 `EcsLabelValue` 配合使用） |
| `Properties.EcsLabelValue` | string | ECS 标签值 |
| `Properties.EcsType` | string | ECS 类型，当前仅支持 `ECS_ALIYUN` |
| `Properties.EnvId` | string | 环境 ID |
| `Properties.MachineInfos` | list | 机器信息列表，位于 `Properties` 下；列表项结构离线摘要未给出，使用前必须查官方 schema，不得凭 ECS API/SDK 参数推断列表项字段 |
| `Properties.TagIds` | list | 标签 ID 列表，长度约束 Min 0 / Max 10 |
| `Properties.Type` | string | 主机组类型，当前仅支持 `ECS` |

- 可用输出属性：`HostGroupId`，用 `{"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}` 获取；离线摘要未提供 `Ref` 返回值。
- 易错点：`ServiceConnectionId` 的资源 schema 类型为 integer，用 `Number` 参数传值时取值必须为整数，不能因参数类型是 `Number` 就传入小数。
- `EcsType`、`Type` 的“当前仅支持”枚举为当前文档记载，可能随版本变化，交付前如有疑问以官方 schema 为准。
- 官方文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup

## 典型场景：流水线引用主机组完成主机部署编排

在同一 ROS 模板中创建主机组与流水线，完成“构建后主机部署”的编排：

1. 声明 `ALIYUN::DEVOPS::HostGroup`，填齐 `Name`、`OrganizationId`、`ServiceConnectionId` 三个必填属性。
2. 声明 `ALIYUN::DEVOPS::Pipeline`，`Content` 为 YAML 文本，构建及构建后的主机部署阶段写在该 YAML 中；两资源共用同一企业 ID。
3. 需要把主机组标识注入 `Content` 时，用 `{"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}` 取值，再配合 `Fn::Sub` / `Fn::Join` 拼接进 YAML 文本；这会形成隐式创建依赖。注入位置与部署步骤键名属于云效流水线 YAML 语法，离线材料未核实，必须查云效官方文档，不得臆造。
4. 若 `Content` 完全由外部参数提供、未引用主机组，而编排要求主机组先就绪，用 `DependsOn` 显式声明顺序。
5. `Outputs` 分别导出已核实输出属性 `PipelineId` 与 `HostGroupId` 供后续使用。

最短占位示例（仅示意结构；逻辑 ID、参数名一律以用户指定为准，占位符不得原样交付）：

```json
{
  "Resources": {
    "<主机组逻辑ID>": {
      "Type": "ALIYUN::DEVOPS::HostGroup",
      "Properties": {
        "Name": {"Ref": "<主机组名称参数>"},
        "OrganizationId": {"Ref": "<企业ID参数>"},
        "ServiceConnectionId": {"Ref": "<服务连接ID参数>"}
      }
    },
    "<流水线逻辑ID>": {
      "Type": "ALIYUN::DEVOPS::Pipeline",
      "Properties": {
        "Content": {"Ref": "<流水线YAML参数>"},
        "Name": {"Ref": "<流水线名称参数>"},
        "OrganizationId": {"Ref": "<企业ID参数>"}
      }
    }
  },
  "Outputs": {
    "<流水线输出名>": {"Value": {"Fn::GetAtt": ["<流水线逻辑ID>", "PipelineId"]}},
    "<主机组输出名>": {"Value": {"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}}
  }
}
```

- 示例中所有 `Ref` 目标参数必须在 `Parameters` 中声明，参数类型与对应属性类型及调用方要求一致。
- Outputs 的 `Label` 等通用写法遵循 `knowledge://clouds/aliyun/products/ros/ros-template.md`；用户明确指定的输出名与表达式逐项按指定落实（以目标资源与属性合法为前提）。
- 资源带 `Condition` 时，引用其属性的输出应使用同一条件（见下节）。

## 引用、命名与条件规则

两个运算符的合法目标必须分别区分，不得合并为同一组：

- `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数。
- `Fn::GetAtt`：只能获取已声明资源的合法属性（本页资源为 `PipelineId`、`HostGroupId`）；第一个元素必须是已声明资源的逻辑 ID，参数和伪参数不能作为被取属性的资源，属性名必须在该资源的可导出属性列表内。

逻辑 ID 保留（通用强制约束）：

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、引用目标与元数据同样优先于本页示例；未授权改动的部分必须原样保留。本页示例中的占位符 ID 不代表任何场景的命名要求。

条件与选择性创建：

- 在 `Conditions` 中定义条件，例如用 `Fn::Equals` 比较 `{"Ref": "<选择参数>"}` 与期望值；条件名与分支取值由用户需求决定。
- 资源条目与 `Outputs` 条目通过 `Condition` 字段关联条件名；条件不成立时资源不创建。
- 资源带 `Condition` 时，通过 `Fn::GetAtt` 引用该资源属性的输出应使用同一条件，避免条件不成立时输出指向不存在的资源。
- 按条件选择性创建是 ROS 通用能力，不是 DEVOPS 的产品限制；场景选择不得推广为产品的全局限制。

## 模板编写通用约束

1. 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值，也不主动添加用户未要求的资源、条件或输出；可选能力（如 ECS 标签筛选 `EcsLabelKey`/`EcsLabelValue`、`TagIds`、环境绑定 `EnvId`）可以介绍，但须说明启用条件后再写入。
2. 用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
3. `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不放在 `Resources` 的 `Properties` 下，不主动添加；参数元数据通用规范见 `knowledge://clouds/aliyun/products/ros/template-parameters.md`。
4. 参数级字段（如 `Required`）本页未核实，须区分两种情况：用户明确指定的（如要求参数必填、指定元数据字段与值）逐字写入 `Parameters` 下对应参数定义，逐项按指定落实，不得因本页未核实而扣写或改写（与上文逻辑 ID、引用目标保留规则一致）；需要确认语法时先查本地 `knowledge://clouds/aliyun/products/ros/template-parameters.md`，再查官方 ROS 模板参数语法，离线仍无法确认时按题面交付并标注未核实项。用户未要求且本页未核实的字段，未确认前不主动写入，不臆断其有效或无效。
5. 嵌套字段必须写明所属资源与完整属性路径（如 `ALIYUN::DEVOPS::HostGroup` 的 `Properties.TagIds` 是 `Properties` 下的列表，不是独立资源）；区分 `Properties`、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。
6. 任务必需但本页未确认的字段，先查询目标官方 schema（`GetResourceType` 或官方资源文档）；无法确认时明确说明缺口，不臆造参数、取值、嵌套结构或产品范围。
7. 本页资源类型约束仅适用于上述两类资源，不据此删除或限制模板中其他既有资源。

## 查询顺序与重试

1. 先读本地知识：本页与 `knowledge://clouds/aliyun/products/ros/ros-template.md`（参数元数据另见 `template-parameters.md`）；必要时在 `knowledge://clouds/aliyun` 下按资源类型名检索。
2. 本地未覆盖的字段：用 `aliyun_api` 调 `GetResourceType`（`product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<资源类型>"}`）核实属性与输出；或用 `aliyun_doc_search`（ROS 传 category_id=28850）查官方文档；摘要不够时用 `web_fetch` 获取完整文档。
3. 当前环境没有 `aliyun_api` / `aliyun_doc_search` 工具时（离线环境可能不提供），按本页已核实字段交付，明确标注未核实项、仅完成离线校验；不得臆造字段，也不得宣称已执行云端 `ValidateTemplate` 或部署。
4. 遇到服务暂时不可用、DNS 解析失败、超时等临时性错误：短暂等待后对同一调用重试一次；仍失败则按临时故障如实报告，回退到本页已核实字段继续交付，并标注未核实项。不得把临时失败当作 API 或资源类型不受支持，也不得借机臆造字段。
5. 枚举与“当前仅支持”类约束、列表项结构等版本敏感信息，交付前如有疑问以官方 schema 为准。

## 必要校验（离线）

1. 模板可解析为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. 仅声明用户要求的资源类型；每个资源的 `Properties` 包含全部必填字段且类型正确（尤其 `ServiceConnectionId` 为 integer）。
3. `Ref` 目标为已声明参数、已声明资源或支持的伪参数；`Fn::GetAtt` 目标为已声明资源，且属性在该资源可用输出列表内（`PipelineId`、`HostGroupId`）。
4. 可选字段仅在用户要求或条件需要时出现；`EcsType` 仅 `ECS_ALIYUN`、`Type` 仅 `ECS`、`TagIds` 长度 0–10 满足约束。
5. 用户指定的逻辑 ID、参数名、参数元数据、引用表达式与输出逐项一致；`Outputs` 仅导出要求的属性。
6. `Condition` 引用的条件名已在 `Conditions` 中定义；条件资源与其依赖输出的条件保持一致。
7. 官方摘要未覆盖的字段（如 `MachineInfos` 列表项结构、`Content` 的 YAML 语法、`Ref` 返回值）使用前按上述查询顺序核实。
8. 以上校验仅覆盖模板结构与离线正确性，不验证企业 ID、服务连接的有效性、权限、库存、云端部署或运行时健康，不得据此宣称部署成功。

## 官方来源

- `ALIYUN::DEVOPS::Pipeline`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline
- `ALIYUN::DEVOPS::HostGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup

本页字段与输出属性依据上述官方文档的离线 GetResourceType 摘要核实；来源 URL 仅记录出处，不需要联网抓取。未覆盖字段与版本差异以实时官方文档和 ROS `GetResourceType` 结果为准。
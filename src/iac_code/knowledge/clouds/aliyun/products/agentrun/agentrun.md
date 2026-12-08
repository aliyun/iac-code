# AgentRun ROS 产品参考

本页地址：`knowledge://clouds/aliyun/products/agentrun/agentrun.md`。

适用范围：在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中声明并管理智能体运行模板资源 `ALIYUN::AgentRun::Template` 的典型场景。属性类型、必填项、枚举、范围与输出属性依据官方 ROS 资源文档与 `GetResourceType` 核实；本页仅覆盖模板生成与离线校验层面的知识，不代表库存、权限、部署或运行时健康已验证。未覆盖的嵌套子字段、条件必填关系与版本/地域差异以目标官方 schema 为准。

## 导航与查阅顺序

1. 生成任何 ROS 模板前，先读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、常用函数、Outputs 约定与校验流程。
2. 涉及参数元数据（`AssociationProperty`、`AssociationPropertyMetadata`、`Label`、分组等）时查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；这些键位于 `Parameters` 下对应参数的定义内。
3. 产品归属不明时查 [产品导航](knowledge://clouds/aliyun/products/index.md)。
4. 本页未覆盖但任务必需的字段（嵌套子字段、条件必填关系、未确认返回值、版本差异）：用环境提供的 schema 查询工具调用 ROS `GetResourceType`（`ResourceType=ALIYUN::AgentRun::Template`）。若环境提供 `aliyun_api_doc`，调用 `aliyun_api_doc(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::AgentRun::Template"})`；共享 Wiki 技能文档以 `aliyun_api` 指代同一查询，环境提供 `aliyun_api` 时亦可用之。文档搜索用 `aliyun_doc_search`（ROS 类目 `category_id=28850`）或文末官方文档 URL。仍无法确认时，在交付说明中写明该字段未核实，不得臆造。

离线故障处理（按错误类型区分，不得混用）：

- `GetResourceType` 返回 “API metadata … temporarily unavailable” 属临时故障：短暂等待后重试同一调用一次；仍失败则如实报告临时失败，不得据此判定该资源或 API 不受支持。
- `aliyun_doc_search` / `web_fetch` 报 `[Errno -3] Temporary failure in name resolution` 属环境网络不可用：换关键词重复调用不会成功，应停止重试，改用本页已核实字段与用户给定约束，并注明未核实项。
- 部分执行环境不提供 `aliyun_api` / `ros_stack` 等在线校验工具，无法调用 `ValidateTemplate`；此时以离线校验（JSON 解析＋回读逐项核对）为准，不宣称做过 API 校验。

## 资源定位与依赖

- `ALIYUN::AgentRun::Template` 用于声明并管理 AgentRun 智能体运行模板（沙箱运行环境）。唯一必填属性为 `TemplateName`（string），资源可独立声明，无强制依赖的其他 ROS 资源。最小可用声明只含 `TemplateName`，可为字面量或 `Ref` 已声明参数。典型用法：给出模板名称与类型（`TemplateType`），按需配置计算规格（`Cpu`、`Memory`、`DiskSize`）与沙箱行为（`EnableAgent`、`SandboxIdleTimeoutInSeconds`）。
- 可选配置用于对接配套云服务：`OssConfiguration`（OSS）、`NasConfig`（NAS）、`LogConfiguration`（日志）、`ArmsConfiguration`（ARMS）、`NetworkConfiguration`（网络）、`CredentialConfiguration`（凭据）、`ExecutionRoleArn`（RAM 执行角色 ARN）、`WorkspaceId`（工作空间）、`ContainerConfiguration`（容器镜像）。这些配置应指向用户提供的已有工作空间、角色或存储/网络资源，仅在用户明确要求时写入；具体关联资源类型与取值以用户输入和官方 schema 为准。
- 配套配置可按需启用。提供某个配置对象或列表时，按下表补齐其必填子项。关联存储、网络和角色的实际取值由调用方提供或通过已声明的资源引用取得。
- 其他 AgentRun 资源类型未在本离线目录覆盖，涉及时查询官方 ROS 资源目录。本页资源类型约束仅适用于 `ALIYUN::AgentRun::Template`，不得据此删除或改写模板中既有的非目标资源。

## 属性定义与约束

以下字段均属于 `ALIYUN::AgentRun::Template` 的 `Properties`。配置项具体位于对象或对象列表内部，例如 `Properties.LogConfiguration.Project` 与 `Properties.OssConfiguration[i].BucketName`。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `TemplateName` | string | 是 | 模板名称 |
| `TemplateType` | string | 否 | 枚举：`CodeInterpreter`、`AllInOne`、`CustomImage`、`ComputerUse`、`Browser` |
| `TemplateConfiguration` | map | 否 | 灵活对象结构，随 `TemplateType` 变化；内部字段先查官方 schema |
| `ContainerConfiguration` | map | 否 | 容器配置；仅允许基于 Browser/Code Interpreter 基础镜像的镜像 |
| `Cpu` | integer | 否 | CPU 资源配置，单位核，最小 2 |
| `Memory` | integer | 否 | 内存资源配置，单位 MB，最小 2048 |
| `DiskSize` | integer | 否 | 磁盘大小，单位 MB，最小 512 |
| `SandboxIdleTimeoutInSeconds` | integer | 否 | 沙箱空闲超时，单位秒，最小 0 |
| `EnableAgent` | boolean | 否 | 是否启用沙箱 agent |
| `AllowAnonymousManage` | boolean | 否 | 是否允许匿名管理 |
| `EnvironmentVariables` | map | 否 | 环境变量 |
| `Description` | string | 否 | 模板描述 |
| `ExecutionRoleArn` | string | 否 | 执行角色 ARN |
| `WorkspaceId` | string | 否 | 工作空间 ID |
| `OssConfiguration` | list | 否 | OSS 配置；提供时至少 1 个列表项（Length Min 1） |
| `NasConfig` | map | 否 | NAS 配置 |
| `NetworkConfiguration` | map | 否 | 网络配置 |
| `LogConfiguration` | map | 否 | 日志配置 |
| `ArmsConfiguration` | map | 否 | ARMS 配置 |
| `CredentialConfiguration` | map | 否 | 凭据配置 |

### 配置对象及列表

| 配置路径 | 启用时的字段与约束 |
| --- | --- |
| `Properties.ArmsConfiguration` | `ArmsLicenseKey`（字符串）与 `EnableArms`（布尔值）必填，`CmsWorkspace` 可选。许可证密钥用敏感参数传入。 |
| `Properties.CredentialConfiguration` | `CredentialName`（字符串）必填。 |
| `Properties.ContainerConfiguration` | `ImageRegistryType` 必填，可取 `ACR`、`ACREE`、`CUSTOM`。可选项为 `AcrInstanceId`、`Image`（字符串）、`Command`（字符串列表）、`Port`（整数，1–65535）。 |
| `Properties.LogConfiguration` | `Project` 与 `Logstore`（均为字符串）必填。 |
| `Properties.NetworkConfiguration` | `NetworkMode` 必填，可取 `PRIVATE`、`PUBLIC`、`PUBLIC_AND_PRIVATE`。可选项为 `VpcId`、`SecurityGroupId`（字符串）和 `VSwitchIds`（字符串列表，提供时至少一项）。 |
| `Properties.OssConfiguration[i]` | 每个列表项必须同时填写 `BucketName`、`MountPoint`、`Permission`、`Prefix` 和 `Region`（均为字符串）。`Permission` 可取 `READ_ONLY`、`READ_WRITE`。 |
| `Properties.NasConfig` | 可选项为 `UserId`、`GroupId`（整数）和 `MountPoints`（对象列表，提供时至少一项）。列表项可含 `EnableTLS`（布尔值）、`MountDir` 和 `ServerAddr`（字符串）。 |
条件规则与易错差异：

- `TemplateConfiguration` 内部结构取决于 `TemplateType`，先确认类型再查对应官方 schema；`ContainerConfiguration` 镜像必须基于 Browser/Code Interpreter 基础镜像。二者不能套用固定字段。
- 数值约束是官方核实的下限而非默认值，上限与默认值未核实、不得虚构：`Cpu` ≥ 2（核）、`Memory` ≥ 2048（MB）、`DiskSize` ≥ 512（MB）、`SandboxIdleTimeoutInSeconds` ≥ 0（秒）。单位易错：`Cpu` 为核，`Memory`/`DiskSize` 为 MB。
- `OssConfiguration` 是 list（最小长度 1），其余 `*Configuration` 与 `NasConfig` 为 map，不要混用结构；`OssConfiguration` 提供空列表违反约束。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；上表可选能力仅在用户要求或满足启用条件时写入。用户以文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；明确选择默认或自定义配套云服务时，将选择写入对应属性并回读确认。
- 某次场景只使用最小属性集、只创建部分环境或指定特定命名，属任务级约束，不能推广为产品全局限制或“其他属性不可用”。

## 参数、引用与命名规则

- `TemplateName` 等输入常由调用方通过 `Parameters` 提供（如 `Type: String` 参数），在 `Properties` 中用 `Ref` 引用；参数值由调用方提供，不在模板内固化。用户要求由调用方提供的参数不设置 `Default`；类型、`AllowedValues` 等按用户要求逐项落实。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数（如共享 Wiki 示例中的 `ALIYUN::StackId`；完整清单以官方 ROS 文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，形如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；不能把参数或伪参数作为被取属性的资源。以上两条规则的合法目标集合不同，分别适用，不得合并表述。
- 通用命名约束：用户明确指定的资源逻辑 ID 应逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代；参数名与输出名同理。用户指定的命名及未授权改动的部分必须原样保留。
- 参数元数据 `AssociationProperty`、`AssociationPropertyMetadata`、`Label` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不主动添加未指定的元数据。未核实的元数据键（如 `Required`）不得写成推荐键，以 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) 与官方 schema 为准。

## 输出属性

- `Fn::GetAtt` 可用输出属性（已核实）：`TemplateArn`、`TemplateId`、`TemplateName`，可在模板 `Outputs` 中引用，如 `{"Fn::GetAtt": ["<资源逻辑ID>", "TemplateId"]}`。
- 本页官方摘要未确认该资源 `Ref` 的返回值；需要时查询官方 schema，不得假设 `Ref` 等价于某个 `Fn::GetAtt` 属性。
- 输出属性 `TemplateName` 与输入属性 `Properties.TemplateName` 同名但位置不同：前者用 `Fn::GetAtt` 获取，后者在 `Properties` 中声明。
- 输出元数据遵循共享 Wiki [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 的约定（输出定义 `Label` 供控制台展示）；用户明确指定输出字段时按用户指定逐项落实，未授权改动的部分保留。
- 资源带 `Condition` 时，引用该资源的输出应声明相同 `Condition`，避免引用未创建的资源。

## 条件创建与最短示例

以下模板根据 `Environment` 参数决定是否创建 AgentRun 模板，资源及其 ID 输出共用条件 `CreateTemplate`。每次都需要创建时，可省略环境参数、`Conditions` 和两个 `Condition`。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "TemplateName": {
      "Type": "String",
      "Label": {"en": "Template name", "zh-cn": "模板名称"}
    },
    "Environment": {
      "Type": "String",
      "AllowedValues": ["Example", "Production"],
      "Label": {"en": "Environment", "zh-cn": "环境"}
    }
  },
  "Conditions": {
    "CreateTemplate": {"Fn::Equals": [{"Ref": "Environment"}, "Example"]}
  },
  "Resources": {
    "AgentTemplate": {
      "Type": "ALIYUN::AgentRun::Template",
      "Condition": "CreateTemplate",
      "Properties": {"TemplateName": {"Ref": "TemplateName"}}
    }
  },
  "Outputs": {
    "AgentTemplateId": {
      "Condition": "CreateTemplate",
      "Label": "AgentRun 模板 ID",
      "Value": {"Fn::GetAtt": ["AgentTemplate", "TemplateId"]}
    }
  }
}
```

可验证点：`TemplateId` 属已核实输出属性；`Ref` 指向已声明参数；`Fn::GetAtt` 指向已声明资源；条件资源与其输出的 `Condition` 一致且已在 `Conditions` 中声明。

## 必要校验

交付前离线校验：

1. 写入后回读文件，用 `python3` 的 `json.load` 确认 JSON 可解析。
2. 资源 `Type` 逐字为 `ALIYUN::AgentRun::Template`；必填 `TemplateName` 已给出；每个资源显式给出 `Properties`。
3. 使用可选配置时，核对顶层约束、配置对象的必填子项及数组元素类型。按模板类型单独确认 `TemplateConfiguration` 的内部结构。
4. 逐项核对用户要求：逻辑 ID、参数名与类型、`Ref` / `Fn::GetAtt` 表达式、Outputs 名称与取值属性逐字一致；`Ref` / `Fn::GetAtt` 目标均已声明且合法，`Fn::GetAtt` 属性限于 `TemplateArn`、`TemplateId`、`TemplateName`；条件资源与其输出 `Condition` 一致且已声明。
5. 确认仅声明用户指定的资源、参数和输出；用户指定的命名及未授权改动部分原样保留。
6. 此类交付只证明模板生成与离线校验；库存、权限、可部署性与运行时健康未经验证，不得如此宣称。

## 官方来源

- 官方 ROS 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template
- 顶层及嵌套属性、枚举和输出以官方资源文档及 ROS `GetResourceType` 为准。

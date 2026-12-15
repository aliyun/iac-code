# AgentRun

AgentRun 是阿里云的智能体运行服务，为 AI 智能体提供托管沙箱运行环境（代码执行、浏览器操作等），见[产品指南](https://help.aliyun.com/zh/agentrun/)。ROS 原生模板用 `ALIYUN::AgentRun::Template` 创建并管理智能体运行模板：一次声明确定沙箱类型、计算规格、沙箱行为与配套云服务接入。本页给出选型结论、参数类型与返回值速查和专题导航；完整字段定义以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template) 为准。

本文约束仅适用于 `ALIYUN::AgentRun::Template`；其他 AgentRun 资源类型未收录，涉及时查官方 ROS 资源目录。不要把本文约束套用到其他资源，也不要据此删除或改写模板中既有的非目标资源。

## 核心选型

- **先定沙箱能力，再定类型与配置结构**：`TemplateType` 决定沙箱能力，也决定 `TemplateConfiguration` 的内部结构，二者一起确认；自定义镜像另有基础镜像限制。规格下限、单位与沙箱行为见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)。
- **可选能力按需声明**：只写用户要求、必填或条件必填的字段，不为“完整”补默认值；用户明确指定的模式、版本或规格即使等于服务默认值也显式写入。参数/输出元数据与取值白名单同样只按任务明确指定写入，规则见[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)。
- **配套云服务先定资源来源**：OSS/NAS、网络、日志、ARMS、凭据、执行角色与工作空间都指向真实资源或权限；先决定复用已有资源还是引用同栈声明的资源，再按启用条件补齐必填子项，见[接入配套云服务](knowledge://clouds/aliyun/products/agentrun/cloud-service-integration.md)。
- **更新已部署资源栈先分类再变更**：`TemplateName`（模板身份）与 `TemplateType`（沙箱类型）不允许原地更新，其余顶层属性允许更新；官方未说明改动这两个属性时 ROS 是替换还是失败，改前先核实实际处理方式并用更改集预览，配合 `DeletionPolicy: Retain` 与资源栈删除保护防误删。迁移路径、替换更新开关与保护细节见[配置变更与既有资源保护](knowledge://clouds/aliyun/products/agentrun/configuration-changes-and-protection.md)；纯新建或仅改模板文本不必读该专题，文本保留见下条。
- **是否按环境创建**：选择性创建时用 `Conditions` 同时控制资源与引用它的输出；每次都创建可省略条件。局部修改既有模板时，未被引用的条件与参数也要保留；回读方法、可用输出与引用边界见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)。
- **类型名不是逻辑 ID**：`Template` 是资源类型短名，不是实例逻辑 ID；资源声明、参数绑定与 `Ref`/`Fn::GetAtt` 引用一致使用调用方给定的逻辑 ID。绑定细则见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)。

## 参数类型与返回值

唯一必填顶层属性是 `TemplateName`（string，取值可为字面量或 `Ref` 已声明参数），其余均可选；资源可独立声明，不强制同栈创建其他 ROS 资源。参数 `Type` 跟随资源属性类型：

- `Number`（整数）：`Cpu`、`Memory`、`DiskSize`、`SandboxIdleTimeoutInSeconds`。
- `Boolean`：`AllowAnonymousManage`、`EnableAgent`。
- `Json`（对象或列表）：仅 `OssConfiguration` 是 list；`ArmsConfiguration`、`ContainerConfiguration`、`CredentialConfiguration`、`EnvironmentVariables`、`LogConfiguration`、`NasConfig`、`NetworkConfiguration`、`TemplateConfiguration` 是 map。
- `String`：`TemplateName`、`Description`、`ExecutionRoleArn`、`TemplateType`、`WorkspaceId`。

`Fn::GetAtt` 可用返回属性仅 `TemplateId`、`TemplateArn`、`TemplateName`，分别对应模板的 ID、ARN 与名称；调用方以文字描述指定返回内容时按语义对应，描述词不是资源名或逻辑 ID。`Ref` 该资源的返回值未经官方确认，不得假设等价于某个返回属性，也不要用输入参数替代返回值。启用某项配置后的条件必填子项按[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template) 核对。

## 关键约束

- **查阅经济性**：入口与专题给出的类型名、属性类型、约束与返回属性均已对照[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)核实，可直接采用；在线查询只针对本次新增/修改且未覆盖的字段，全部已覆盖时（含新建、全量参数化与仅编辑文本）跳过在线查询直接离线校验，用本页即可。要求原样保留的既有字段不重新核实。只在出现对应决策时读「核心选型」各条目链接的专题，不通读全部专题；核实未覆盖字段、按任务指定写参数/输出元数据或查询/校验报错时读[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)。
- 某次任务的最小属性集、特定命名或部分环境创建是任务级要求，不能推广为产品全局限制，也不能据此认为其他属性不可用。
- 离线校验（JSON 解析＋回读核对）通过不代表库存、权限、可部署性、云端更新结果或运行时健康已验证，不得如此宣称；查询命令、元数据规则与重试降级见[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)。

## 通用查询

- 通用 ROS 模板结构、条件部署、函数与 Outputs 约定见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数元数据与分组见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属不明查[产品导航](knowledge://clouds/aliyun/products/index.md)。

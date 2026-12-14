# AgentRun

AgentRun 是阿里云的智能体运行服务，为 AI 智能体提供托管的沙箱运行环境（代码执行、浏览器操作等），见[产品指南](https://help.aliyun.com/zh/agentrun/)。在 ROS 中用 `ALIYUN::AgentRun::Template` 声明并管理智能体运行模板（沙箱运行环境）：一次声明确定沙箱类型、计算规格、沙箱行为与配套云服务接入。

## 核心选型

- **先定沙箱能力，再定类型与配置结构**：`TemplateType` 决定沙箱能力，也决定 `TemplateConfiguration` 的内部结构，二者必须一起确认；自定义镜像另有基础镜像限制。见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)。
- **多场景能力不同就拆分模板**：同一资源栈内多个环境或业务场景需要代码执行、浏览器操作等不同沙箱能力时，按环境条件创建多个不同 `TemplateType` 的模板，不要让单一模板跨场景复用；类型与配置成对、模板与输出同条件的细节见[多场景沙箱选型与条件创建](knowledge://clouds/aliyun/products/agentrun/multi-scenario-sandbox-selection-and-conditional-creation.md)。
- **可选能力按需启用**：可选属性仅在用户要求或满足启用条件时写入，不主动补齐默认值；用户以文字明确指定的模式、版本或规格，即使等于服务默认值也要显式落实到对应属性。规格下限、单位与沙箱行为见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)。
- **配套云服务先定资源来源**：OSS/NAS 挂载、网络、日志、ARMS 监控、凭据、执行角色与工作空间都指向真实资源，先决定复用已有资源还是引用同栈创建的资源，再按启用条件补齐必填子项。见[接入配套云服务](knowledge://clouds/aliyun/products/agentrun/cloud-service-integration.md)。
- **是否按环境创建与名称绑定**：多环境选择性创建时用 `Conditions` 同时控制资源与其输出；每次都创建可省略条件。调用方绑定名即资源逻辑 ID，条件创建、输入绑定与输出元数据边界见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)。

## 关键约束

- 唯一必填属性是 `TemplateName`（string）；资源可独立声明，无强制依赖的其他 ROS 资源。最小可用声明只含 `TemplateName`，可为字面量或 `Ref` 已声明参数；启用某项配置后的条件必填子项按对应资源定义核对（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)）。
- 本页与专题的约束仅适用于 `ALIYUN::AgentRun::Template`；其他 AgentRun 资源类型未收录于离线目录，涉及时查询官方 ROS 资源目录，不得据此删除或改写模板中既有的非目标资源。
- 某次任务只使用最小属性集、特定命名或只创建部分环境，属任务级约束，不能推广为产品全局限制或“其他属性不可用”。
- 离线校验（JSON 解析＋回读核对）通过仅说明模板可解析、字段符合约束，不代表库存、权限、可部署性或运行时健康已验证，不得如此宣称。

## 查阅顺序与工具选择

1. 生成任何 ROS 模板前，先读 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、常用函数（`Ref` / `Fn::GetAtt` 的合法目标）、Outputs 约定与校验流程。
2. 参数元数据（`Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata`、分组等）查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)与[参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)；这些键位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。资源 schema 里的属性描述仅用于理解字段，不是参数 `Description`，未获指定时不写入。`Required` 只影响控制台前端显示，不参与校验；调用方要求执行时必须提供且无默认值的外部输入时，省略 `Default` 表达，细节见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)。
3. 产品归属不明时查[产品导航](knowledge://clouds/aliyun/products/index.md)。
4. 本页与专题未覆盖但任务必需的字段（嵌套子字段、条件必填关系、未确认返回值、版本/地域差异），用 ROS `GetResourceType`（`ResourceType=ALIYUN::AgentRun::Template`）核实：环境提供 `aliyun_api_doc` 时调用 `aliyun_api_doc(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::AgentRun::Template"})`；共享 Wiki 以 `aliyun_api` 指代同一查询，环境提供时亦可用。文档检索用 `aliyun_doc_search`（ROS 类目 `category_id=28850`）或文中官方链接。仍无法确认时，不得推断或臆造该字段的必填性、取值或返回语义。

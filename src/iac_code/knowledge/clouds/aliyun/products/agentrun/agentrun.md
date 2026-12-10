# AgentRun

AgentRun 是阿里云的智能体运行服务，为 AI 智能体提供托管沙箱运行环境，覆盖代码执行、浏览器操作等任务，见[产品指南](https://help.aliyun.com/zh/agentrun/)。在 ROS 原生模板中，用 `ALIYUN::AgentRun::Template` 声明并管理智能体运行模板：一次声明确定沙箱类型、计算规格、沙箱行为与配套云服务接入方式。本页是产品入口，仅保留选型、关键约束与专题导航；字段级细节以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template) 为准。

本文约束仅适用于 `ALIYUN::AgentRun::Template`。其他 AgentRun 资源类型未收录于本目录，涉及时查询官方 ROS 资源目录；不要把本文约束套用到其他资源，也不要据此删除或改写模板中既有的非目标资源。

## 核心选型

- **先定沙箱能力，再定类型与配置结构**：`TemplateType` 决定智能体可获得的沙箱能力，也决定 `TemplateConfiguration` 的内部结构，二者必须一起确认；自定义镜像另有基础镜像限制。见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)。
- **可选能力按需声明**：除 `TemplateName` 外，官方摘要列出的顶层属性均为可选。仅写入用户要求、必填或因启用某项配置而条件必填的字段，不为“完整”而补齐默认值；用户明确指定的模式、版本或规格，即使等于服务默认值，也要显式落实到对应属性。规格下限、单位与沙箱行为见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)。
- **配套云服务先定资源来源**：OSS/NAS 挂载、网络、日志、ARMS 监控、凭据、执行角色与工作空间都指向真实资源或权限。先决定复用调用方已有资源，还是引用同一模板中声明的资源，再按启用条件补齐必填子项。见[接入配套云服务](knowledge://clouds/aliyun/products/agentrun/cloud-service-integration.md)。
- **是否按环境创建**：多环境选择性创建时，用 `Conditions` 同时控制资源与引用该资源的输出；每次都创建时可省略条件。可用输出与引用边界见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)。

## 关键约束

- 唯一必填顶层属性是 `TemplateName`（string）；资源可独立声明，没有强制要求同栈创建的其他 ROS 资源。最小可用声明只包含 `TemplateName`，取值可为字面量或 `Ref` 已声明参数；启用某项配置后的条件必填子项按对应资源定义核对（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)）。
- 某次任务只使用最小属性集、特定命名或只在部分环境创建，是任务级要求，不能推广为 AgentRun 的全局限制，也不能据此认为其他属性不可用。
- 离线校验（JSON 解析＋回读核对）通过仅说明模板结构可解析、字段符合已核实约束，不代表库存、权限、可部署性或运行时健康已验证，不得如此宣称。

## 专题与通用查询

- 字段证据不全、需要查询 ROS schema 或遇到校验工具故障时，见[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)：四步查阅顺序、参数元数据位置、API 与检索命令参数，以及按 DNS 失败、元数据临时不可用、无在线校验工具区分的重试与降级判断。
- 通用 ROS 模板结构、条件部署、函数与 Outputs 约定见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数元数据与分组见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属不明时查[产品导航](knowledge://clouds/aliyun/products/index.md)。

## 官方来源

- AgentRun 产品指南：https://help.aliyun.com/zh/agentrun/
- `ALIYUN::AgentRun::Template` 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template

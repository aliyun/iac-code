# 选择沙箱类型与运行规格

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理 `ALIYUN::AgentRun::Template` 的沙箱能力、计算规格与沙箱行为的设计决策；完整属性类型与嵌套字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template) 为准。

## 类型与配置结构一起定

- `TemplateType` 按智能体需要的沙箱能力选择，官方可选值为 `CodeInterpreter`、`AllInOne`、`CustomImage`、`ComputerUse`、`Browser`；各类型的能力说明见[产品指南](https://help.aliyun.com/zh/agentrun/)。
- `TemplateConfiguration`（map）是灵活对象结构，内部字段随 `TemplateType` 变化：先确定类型，再按入口页的查阅顺序核对对应官方 schema 或 `GetResourceType`，不能跨类型套用固定字段。
- `TemplateType` 的官方枚举是资源属性约束；把 `TemplateType` 暴露为 ROS 参数时，不要仅因资源 schema 有 `AllowedValues` 就自动补参数侧 `AllowedValues`，仅在用户明确要求限制该参数取值时写入。资源枚举用于核对取值，参数元数据仍按用户要求填写。
- 同一资源栈要服务多种不同沙箱能力时，按场景拆分多个不同类型的模板并分别条件创建，见[多场景沙箱选型与条件创建](knowledge://clouds/aliyun/products/agentrun/multi-scenario-sandbox-selection-and-conditional-creation.md)。
- 自定义镜像路径受 `ContainerConfiguration` 约束：仅允许基于 Browser/Code Interpreter 基础镜像的镜像，不能使用任意镜像。启用时 `ImageRegistryType` 必填，按镜像实际来源在 `ACR`、`ACREE`、`CUSTOM` 中选择；可选 `AcrInstanceId`、`Image`（字符串）、`Command`（字符串列表）、`Port`（整数，1–65535）。

## 规格：下限、单位与默认值

- `Cpu` 单位为核，下限 2；`Memory` 单位为 MB，下限 2048；`DiskSize` 单位为 MB，下限 512。最常见的错误是把 `Memory`/`DiskSize` 当成 GB。
- 以上下限是官方核实的最小值，不是服务默认值；上限与默认值未核实，不得虚构。

## 沙箱行为与访问控制

- `SandboxIdleTimeoutInSeconds`（秒，下限 0）：沙箱空闲超时，按业务对空闲保留时长的要求设置。
- `EnableAgent`（boolean）：是否启用沙箱 agent，按任务要求开关。
- `AllowAnonymousManage`（boolean）：是否允许匿名管理，涉及管理访问控制，仅在用户明确要求时开启。
- `EnvironmentVariables`（map）：注入环境变量；敏感取值的传入方式见[接入配套云服务](knowledge://clouds/aliyun/products/agentrun/cloud-service-integration.md)。

## 易错边界

- 单位混淆、把下限当默认值、跨类型套用固定 `TemplateConfiguration` 字段、使用非 Browser/Code Interpreter 基础镜像，都会导致配置错误。
- 除 `TemplateName` 外上述属性均可选，资源可独立声明；不要因能力清单而反推“必须配置”。

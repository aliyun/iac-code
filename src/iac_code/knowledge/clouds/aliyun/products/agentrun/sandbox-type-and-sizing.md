# 选择沙箱类型与运行规格

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理 `ALIYUN::AgentRun::Template` 的沙箱能力、计算规格与沙箱行为设计；属性类型与参数 `Type` 映射见入口「参数类型与返回值」。完整嵌套字段和地域差异以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template) 为准，能力背景见[产品指南](https://help.aliyun.com/zh/agentrun/)。

## 何时采用哪种类型

- `TemplateType` 按智能体实际需要的沙箱能力选择。官方 ROS 摘要列出的可取值为 `CodeInterpreter`、`AllInOne`、`CustomImage`、`ComputerUse`、`Browser`；各取值对应的业务能力以产品指南和当前 schema 为准。
- `TemplateConfiguration` 是灵活对象结构，内部字段随 `TemplateType` 变化。先确定类型，再按[Schema 核实与降级处理](knowledge://clouds/aliyun/products/agentrun/schema-verification.md)核对官方 schema 或 `GetResourceType`，不能把某个类型的字段套用到另一个类型。存量栈上迁移 `TemplateType` 见[配置变更与既有资源保护](knowledge://clouds/aliyun/products/agentrun/configuration-changes-and-protection.md)。
- 自定义镜像路径受 `ContainerConfiguration` 约束：仅允许基于 Browser/Code Interpreter 基础镜像的镜像，不能使用任意镜像。启用时 `ImageRegistryType` 必填，按镜像实际来源在 `ACR`、`ACREE`、`CUSTOM` 中选择；可选 `AcrInstanceId`、`Image`（字符串）、`Command`（字符串列表）、`Port`（整数，1–65535）。
- 本页只展开会影响选型与配置结论的属性；其余顶层属性（如 `Description`）与完整嵌套字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template) 为准。

## 依赖什么资源与条件

- 除 `TemplateName` 外，本页属性均可选；不需要额外计算或镜像配置时，不要因能力清单而反推“必须配置”。
- 规格属于模板声明本身，不要求同栈创建 ECS、容器或其他计算资源；但所选规格必须满足业务负载和官方下限。
- 镜像路径依赖用户已准备好的镜像仓库与镜像；如果镜像来自 ACR/ACREE，相关实例和访问权限需由调用方确认，模板不应固化未核实的实例信息。

## 规格与行为判断

- `Cpu` 单位为核，官方下限 2；`Memory` 单位为 MB，官方下限 2048；`DiskSize` 单位为 MB，官方下限 512。最常见的错误是把 `Memory` 或 `DiskSize` 当成 GB。
- 以上数值是官方核实的最小值，不是服务默认值；上限和默认值未核实，不得虚构。用户明确给定规格时逐项写入并回读。
- `SandboxIdleTimeoutInSeconds`（秒，官方下限 0）控制沙箱空闲超时，按业务对空闲保留时长的要求设置。
- `EnableAgent` 决定是否启用沙箱 agent，按任务要求开关；`AllowAnonymousManage` 涉及匿名管理访问控制，仅在用户明确要求时开启。
- `EnvironmentVariables` 用于注入环境变量。敏感取值应由调用方传入并按敏感参数处理，见[接入配套云服务](knowledge://clouds/aliyun/products/agentrun/cloud-service-integration.md)。

## 易错边界

- 单位混淆、把官方下限当默认值、跨 `TemplateType` 套用固定 `TemplateConfiguration` 字段、使用非 Browser/Code Interpreter 基础镜像，都会导致配置错误。
- `TemplateConfiguration` 的嵌套字段没有通用固定清单；未核实前不要臆造字段名或必填关系。

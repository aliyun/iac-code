# 多场景沙箱选型与条件创建

返回 [AgentRun 产品入口](knowledge://clouds/aliyun/products/agentrun/agentrun.md)。本页处理同一 ROS 资源栈中不同环境或业务场景需要不同 AgentRun 沙箱能力（例如一个环境执行代码、另一个环境操作浏览器）时的模板拆分与条件创建；单一模板的类型选择、规格与自定义镜像限制见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)，同一模板按环境条件创建与输出引用边界见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)。完整属性与嵌套结构以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)为准。

## 何时拆分为多个模板

- `TemplateType` 是单值枚举（官方取值见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)）：一个资源声明只能为该属性选择一个值；`TemplateConfiguration` 是随该类型变化的灵活对象结构，类型与配置必须成对匹配（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-agentrun-template)）。
- 不同环境或业务场景需要代码执行、浏览器操作等不同能力且不能由同一类型满足时，应分别声明多个 `ALIYUN::AgentRun::Template`，而不是固定一个类型后在不同场景只切换 `TemplateConfiguration`：沙箱能力不随配置切换，配置结构仍按原类型校验，容易结构不匹配或跨场景误用。
- 拆分判断边界是所需能力与类型、配置结构是否一致：各场景只是同一沙箱能力下的规格、超时或配套服务差异时，优先评估参数化单一模板并按环境条件创建（见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)）；类型不同就拆分，不要用“更复杂的配置”补足另一种能力。
- 与“同一模板按环境条件创建”的区分：后者解决一个类型在部分环境是否创建；本页解决不同能力应声明为不同类型。不要把多个类型合并进一个资源，也不要用同一个条件笼统控制多个不同类型的模板。
- 考虑用同一类型（例如 `AllInOne`）覆盖多个场景时，先以[产品指南](https://help.aliyun.com/zh/agentrun/)与官方 schema 确认该类型的能力范围；未核实前不要凭类型名合并场景。各场景可由同一类型同一套配置结构满足时，单一模板（必要时按环境条件创建）即可。
- 每个模板使用独立资源逻辑 ID，并把该模板的 `TemplateName`、`TemplateType`、`TemplateConfiguration` 及其他启用属性成组绑定；考虑 `CustomImage` 时先核对 Browser/Code Interpreter 基础镜像限制（见[选择沙箱类型与运行规格](knowledge://clouds/aliyun/products/agentrun/sandbox-type-and-sizing.md)）。

## 条件创建与结果引用

- 只在部分环境创建时，为每个能力与环境组合声明独立条件（例如 `CreateCodeEnv`、`CreateBrowserEnv`），并让该模板资源与引用它的输出使用同一条件；两个环境同时需要不同能力时可同时创建，业务要求互斥选择时才使用互斥条件。
- 条件按“模板—输出”对内一致，不要让一个条件笼统控制所有模板，也不要让多个模板共用一个输出；各模板的 `TemplateConfiguration` 按各自类型准备，不复用同一份配置对象。
- 下游只引用同条件下已创建模板的返回属性，已核实 `Fn::GetAtt` 属性为 `TemplateArn`、`TemplateId`、`TemplateName`（见[条件创建与结果引用](knowledge://clouds/aliyun/products/agentrun/conditional-deployment-and-outputs.md)）。

以下局部片段假设 `CreateCodeEnv`、`CreateBrowserEnv` 已在 `Conditions` 中声明，只展示“类型与配置成对、资源与输出同条件”的绑定方式，不是完整模板；名称仅示意结构，实际使用用户指定的逻辑 ID、参数名与取值：

```json
{
  "CodeSandbox": {
    "Type": "ALIYUN::AgentRun::Template",
    "Condition": "CreateCodeEnv",
    "Properties": {
      "TemplateName": {"Ref": "CodeSandboxTemplateName"},
      "TemplateType": "CodeInterpreter",
      "TemplateConfiguration": {"Ref": "CodeSandboxTemplateConfiguration"}
    }
  },
  "BrowserSandbox": {
    "Type": "ALIYUN::AgentRun::Template",
    "Condition": "CreateBrowserEnv",
    "Properties": {
      "TemplateName": {"Ref": "BrowserSandboxTemplateName"},
      "TemplateType": "Browser",
      "TemplateConfiguration": {"Ref": "BrowserSandboxTemplateConfiguration"}
    }
  }
}
```

对应输出只引用已创建的模板，并使用与该模板相同的条件：

```json
{
  "CodeSandboxId": {
    "Condition": "CreateCodeEnv",
    "Value": {"Fn::GetAtt": ["CodeSandbox", "TemplateId"]}
  },
  "BrowserSandboxId": {
    "Condition": "CreateBrowserEnv",
    "Value": {"Fn::GetAtt": ["BrowserSandbox", "TemplateId"]}
  }
}
```

## 依赖与输入绑定

- 多个 `ALIYUN::AgentRun::Template` 可同栈并存，模板之间没有强制 ROS 依赖；不要用 `DependsOn` 表达“能力不同”，按条件与引用关系组织即可。
- 共享的 `WorkspaceId`、网络、存储、日志、凭据、执行角色等配置是否相同由各场景业务决定，按每个模板分别选择复用已有资源或同栈创建（见[接入配套云服务](knowledge://clouds/aliyun/products/agentrun/cloud-service-integration.md)）。
- 多个模板会重复出现同名属性。逐项核对每个资源的 `Ref` 与 `Fn::GetAtt` 目标，参数取值与该模板的 `TemplateType` 和 `TemplateConfiguration` 结构对应，不要把一个模板的输入绑定到另一个模板。

## 易错边界

- 固定 `TemplateType` 只改 `TemplateConfiguration`：可能提交与该类型不匹配的结构，也可能让需要浏览器操作的环境拿到代码执行能力；类型与配置必须成对核对。
- 输出跨条件引用：资源带 `CreateCodeEnv` 时，引用它的输出也应带同一条件，不能引用未创建的模板。
- 多模板间误绑输入：同名属性重复出现时把一个模板的参数绑定到另一个模板，会让配置结构跨类型串用。
- 过度拆分：所需能力、类型与配置结构相同的场景仍可复用同一模板并按条件创建；“多能力分模板”只适用于需要不同沙箱能力的情况。

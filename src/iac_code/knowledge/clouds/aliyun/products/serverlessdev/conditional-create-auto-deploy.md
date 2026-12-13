# 按条件创建时的自动部署排查

[返回 Serverless 开发平台入口](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)。两个独立机制的基础说明分别见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)和[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)。

## 何时采用

同一 ROS 模板按环境条件复用 `ALIYUN::ServerlessDev::Project`，不同环境分别需要「只创建项目」和「创建即部署」时阅读本页。

典型故障签名是：预期只建项目的环境，在栈创建阶段就出现项目默认环境，并留下与项目创建时间相近的一次部署记录。即使模板没有另外声明环境或部署资源，也不能排除 `Spec.TemplateConfig` 触发的平台侧动作。

## 先分开判断两个开关

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)明确：`Spec.TemplateConfig` 非空时会自动创建默认环境并完成自动部署，其中 `TemplateName` 必填。ROS [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)中的资源 `Condition` 决定该资源声明是否创建。两者叠加时逐项判断：

| 项目资源的 `Condition` | `Spec.TemplateConfig` | 该声明的结果 |
| --- | --- | --- |
| 不成立 | 省略或已配置 | 不创建项目，也不会由这个未创建的声明触发部署 |
| 成立 | 省略 | 只创建项目，不通过模板配置自动创建默认环境或部署 |
| 成立 | 非空且包含必填 `TemplateName` | 创建项目，同时创建默认环境并自动部署 |

未设置资源 `Condition` 时，项目按普通资源声明创建，仍由是否提供非空 `TemplateConfig` 决定创建阶段是否自动部署。因此，给已有项目声明增加创建条件，不会抵消其模板配置的部署效果；配置模板也不会让条件不成立的资源被创建。

只建项目的已核实写法是省略 `Spec.TemplateConfig`。不要把空对象 `{}`、空字符串或 `null` 当作已核实的部署关闭开关；保留非空配置时，漏写 `TemplateName` 是配置错误，不会退化为「只建项目」。

## 根因定位顺序

1. **确认实际创建的是哪个声明。** 核对本次栈使用的模板、输入参数与资源事件，确认条件的实际结果和已创建项目的逻辑 ID。拆成多个项目声明时还要检查条件是否重叠；另一个条件成立的声明可能才带有模板配置。预期环境不等于实际传入值。
2. **检查已创建声明的部署配置。** 查看其 `Spec.TemplateConfig` 是否存在且非空，并核对 `TemplateName`。同一声明被多个环境复用时，所有使该声明条件成立的环境都会继承这份部署配置；只想建项目时应从对应声明省略它，而不是仅调整资源条件。
3. **对齐环境与部署时间，并区分触发和失败。** 在 Serverless 开发平台核对项目的默认环境与部署记录，确认它们是否随本次项目创建发生；创建之后才出现的部署还应排查其他操作。`Spec.RoleArn` 权限、模板名称或模板参数问题可以解释自动部署为何失败，却不能解释为何会触发，触发原因应先回到非空 `TemplateConfig` 判断。
4. **独立复核输出条件。** 任何通过 `Fn::GetAtt` 引用带条件项目 `Name` 的输出，都要挂该项目资源的同一 `Condition`。漏挂会导致条件不成立时引用不存在的资源，但这不是自动部署的根因。

## 部分环境只建项目时怎么选

- **所有会创建的环境都要部署**：可保留一个带创建条件的项目声明，并提供有效的非空 `Spec.TemplateConfig`。
- **所有会创建的环境都只建项目**：保留一个带创建条件的声明，省略 `Spec.TemplateConfig`。
- **两种模式按环境并存**：一种可直接采用的设计是用两个互斥创建条件，分别声明不带模板配置和带有效模板配置的项目。创建开关仍由资源级 `Condition` 表达，部署开关由对应声明是否包含非空 `Spec.TemplateConfig` 表达；这是基于已证实机制的设计选择，不是官方要求的唯一写法。

拆分的代价是不同模式使用不同资源逻辑 ID，下游引用和输出必须随之调整，不能假定始终存在一个固定项目资源。两个条件必须严格互斥，并检查未命中任何条件的环境是否符合预期。`Name` 的唯一性约束仍然有效；只有两个声明每次至多创建一个时，才可复用同一名称输入。若通过修改环境参数切换模式，变化的是参与创建的逻辑资源，不应理解为在原项目上无损切换部署开关，存量项目与环境的去留须另行评估。

以下为局部片段，不是完整模板。`development`、`production` 只是常见示例值，不是完整环境枚举；其他取值会使两个示例条件都不成立：

```json
"Conditions": {
  "CreateWithoutDeployment": {"Fn::Equals": [{"Ref": "Environment"}, "development"]},
  "CreateWithDeployment": {"Fn::Equals": [{"Ref": "Environment"}, "production"]}
}
```

```json
"Resources": {
  "ProjectWithoutDeployment": {
    "Type": "ALIYUN::ServerlessDev::Project",
    "Condition": "CreateWithoutDeployment",
    "Properties": {"Name": {"Ref": "ProjectName"}}
  },
  "ProjectWithDeployment": {
    "Type": "ALIYUN::ServerlessDev::Project",
    "Condition": "CreateWithDeployment",
    "Properties": {
      "Name": {"Ref": "ProjectName"},
      "Spec": {
        "TemplateConfig": {"TemplateName": "<已核实的项目模板名称>"}
      }
    }
  }
}
```

引用两个项目的输出分别挂对应资源的同一条件，并使用各自的逻辑 ID；不要留下无条件输出同时引用两者：

```json
"Outputs": {
  "ProjectWithoutDeploymentName": {
    "Condition": "CreateWithoutDeployment",
    "Value": {"Fn::GetAtt": ["ProjectWithoutDeployment", "Name"]}
  },
  "ProjectWithDeploymentName": {
    "Condition": "CreateWithDeployment",
    "Value": {"Fn::GetAtt": ["ProjectWithDeployment", "Name"]}
  }
}
```

## 其他条件化写法的核实边界

现有资料摘录没有给出在 `Spec` 或 `Spec.TemplateConfig` 内直接挂 `Condition`，或用 `Fn::If` 等函数在省略配置与非空 map 之间切换的完整示例。本页不据此断言这些语法在整个 ROS 中不受支持，也不把它们写成可用方案。

考虑用单个项目声明切换嵌套属性时，先对照 ROS [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、相关函数官方文档和[项目资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)，并通过 ROS `GetResourceType` 核对资源 schema，确认函数可用位置、省略属性的表达方式及空值语义后再采用。输出与资源挂同一条件只能解决条件不成立时的引用问题，不能取消条件已成立资源的自动部署。

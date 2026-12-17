# 按条件创建时的自动部署排查

[返回 Serverless 开发平台入口](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)。本页自足：前置条件、两个开关的判别表、逐步判据与输出对照片段都集中在下方「按决策先后直查」的对应步骤内，按顺序读一遍即可定位；只有需要基础语法或部署字段细节时，才打开对应链接。

## 何时采用

同一 ROS 模板按环境条件复用 `ALIYUN::ServerlessDev::Project`，不同环境分别需要「只创建项目」和「创建即部署」时阅读本页。典型故障签名：预期只建项目的环境，在栈创建阶段就出现项目默认环境，并留下与项目创建时间相近的一次部署记录；即使模板没有另外声明环境或部署资源，也不能排除 `Spec.TemplateConfig` 触发的平台侧动作。

若问题只是草稿修复（资源类型待补全、业务属性引用绑错对象、条件与输出对齐）而不涉及意外部署，按[入口「按决策先后直查」](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)的修复路径处理即可，不必读本页。

## 按决策先后直查

开查前先备齐三项：本次栈实际传入的参数值、模板中各项目声明的逻辑 ID、该声明是否挂 `Condition` 及其 `Spec` 内容。齐备后按 前置 → ① → ② → ③ 顺序判定，每步的判据就写在该步内，命中即停，无需回到入口或在专题间往返；④ 只在需要解释部署时间或失败原因时才读。

### 前置：先定资源选择

项目创建与自动部署都由 `ALIYUN::ServerlessDev::Project` 这一种资源承担；默认环境与部署记录是非空 `Spec.TemplateConfig` 触发的平台侧动作。现有官方资源目录摘录只列出该类型，未见独立的「环境」或「部署」ROS 资源类型；不要寻找或虚构这类声明来解释部署，也不要改用其他资源类型，存疑时查 ROS `GetResourceType`。选型总览见[入口「核心选型」](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)。

### ① 条件实际结果与本次生效的声明

核对本次栈使用的模板、输入参数与资源事件，确认条件的实际结果和已创建项目的逻辑 ID：预期环境不等于实际传入值。拆成多个项目声明时还要检查条件是否重叠——另一个条件成立的声明可能才带有模板配置；重叠也让同名声明同时进入创建，若多个声明共用同一 `Name`，名称冲突按[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)「同名多声明的取舍」处理。资源 `Condition` 只决定项目是否创建，不是部署开关。仅当需要 `Conditions` 与 `Fn::Equals` 的基础写法时，读[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)的「按条件创建项目」。

### ② 该声明的模板配置是否非空、`TemplateName` 是否填写

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)明确：`Spec.TemplateConfig` 非空时会自动创建默认环境并完成自动部署，其中 `TemplateName` 必填。ROS [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)中的资源 `Condition` 决定该资源声明是否创建。两个开关互不替代，逐项判断：

| 项目资源的 `Condition` | `Spec.TemplateConfig` | 该声明的结果 |
| --- | --- | --- |
| 不成立 | 省略或已配置 | 不创建项目，也不会由这个未创建的声明触发部署 |
| 成立 | 省略 | 只创建项目，不通过模板配置自动创建默认环境或部署 |
| 成立 | 非空且包含必填 `TemplateName` | 创建项目，同时创建默认环境并自动部署 |

未设置资源 `Condition` 时，项目按普通资源声明创建，仍由是否提供非空 `TemplateConfig` 决定创建阶段是否自动部署。因此，给已有项目声明增加创建条件，不会抵消其模板配置的部署效果；配置模板也不会让条件不成立的资源被创建。

同一声明被多个环境复用时，所有使该声明条件成立的环境都会继承这份部署配置；只想建项目时应从该声明省略 `Spec.TemplateConfig`（保留 `Name`），而不是仅调整资源条件。只建项目的已核实写法就是省略它，不要把空对象 `{}`、空字符串或 `null` 当作已核实的部署关闭开关；保留非空配置时，漏写 `TemplateName` 是配置错误，不会退化为「只建项目」。按环境混合两种模式直接用下文「部分环境只建项目时怎么选」；仅当需要模板参数、部署角色等填写细节时，读[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)的「TemplateConfig 的条件必填与依赖」。

### ③ 输出是否挂同一条件

任何通过 `Fn::GetAtt` 引用带条件项目 `Name` 的输出，都要挂该项目资源的同一 `Condition`；漏挂会导致条件不成立时引用不存在的资源，属引用错误，不是自动部署的根因。条件与输出的对照写法见下文「部分环境只建项目时怎么选」末尾的 `Outputs` 片段；只有需要 `Fn::GetAtt` 可用属性、`Fn::Equals` 等基础语法时，才读[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)的「可用的输出写法」「按条件创建项目」。

三步查完即可按结论直接定位要改的位置：

- 条件已成立、但只想建项目 → 只从该声明省略 `Spec.TemplateConfig`，保留 `Name`，不动 `Condition`。
- 项目本就不该在该环境创建 → 只调整资源 `Condition` 或其条件参数，与模板配置无关。
- 条件成立且确实要部署 → 保留非空 `Spec.TemplateConfig` 并填好 `TemplateName`。

### ④ 部署时间与失败原因（按需）

需要解释部署发生时间或自动部署失败原因时再读这一步：在 Serverless 开发平台核对项目的默认环境与部署记录，确认它们是否随本次项目创建发生；创建之后才出现的部署还应排查其他操作。`Spec.RoleArn` 权限、模板名称或模板参数问题可以解释自动部署为何失败，却不能解释为何会触发，触发原因应先回到非空 `TemplateConfig` 判断（即 ②）。角色权限边界见[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)的「部署角色：默认还是自定义」。

## 部分环境只建项目时怎么选

- **所有会创建的环境都要部署**：可保留一个带创建条件的项目声明，并提供有效的非空 `Spec.TemplateConfig`。
- **所有会创建的环境都只建项目**：保留一个带创建条件的声明，省略 `Spec.TemplateConfig`。
- **两种模式按环境并存**：一种可直接采用的设计是用两个互斥创建条件，分别声明不带模板配置和带有效模板配置的项目。创建开关仍由资源级 `Condition` 表达，部署开关由对应声明是否包含非空 `Spec.TemplateConfig` 表达；这是基于已证实机制的设计选择，不是官方要求的唯一写法。

拆分的代价是不同模式使用不同资源逻辑 ID，下游引用和输出必须随之调整，不能假定始终存在一个固定项目资源。两个条件必须严格互斥，并检查未命中任何条件的环境是否符合预期。`Name` 的唯一性约束仍然有效：条件只决定是否创建、不豁免唯一性（[创建项目与命名规划](knowledge://clouds/aliyun/products/serverlessdev/create-project.md)「命名约束」）；只有能证明两个声明每次至多创建一个时，才可复用同一名称输入，否则各取不同合法名称，完整判据见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)「同名多声明的取舍」。若通过修改环境参数切换模式，变化的是参与创建的逻辑资源，不应理解为在原项目上无损切换部署开关，存量项目与环境的去留须另行评估。

以下为局部片段，不是完整模板。`development`、`production` 只是常见示例值，不是完整环境枚举；其他取值会使两个示例条件都不成立。片段中两个声明共用 `ProjectName`，只有上述互斥证明成立时才可这样复用名称输入，否则各取不同合法名称：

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

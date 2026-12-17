# 创建项目与命名规划

[返回 Serverless 开发平台入口](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)。创建即部署的配置见[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)。

## 何时采用

只需要项目本身、部署留待后续安排，或规划新项目的名称、描述、标签时阅读本页；同一模板多个条件声明想共用名称时，读[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)「同名多声明的取舍」。只建项目且不带条件时，本页即完整查阅路径：「命名约束」→「最小声明与参数绑定」，输出取该资源 `Fn::GetAtt` 的 `Name`（见[入口「关键约束」](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)），不必再读部署或输出专题；涉及条件或多环境输出时才读[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)。单独声明 `ALIYUN::ServerlessDev::Project` 并省略 `Spec.TemplateConfig` 即可只创建项目；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)未要求该资源依赖其他资源类型。

## 命名约束（设计前定稿）

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)属性表与 ROS `GetResourceType` 属性摘要：

- `Name`（string）必填，需唯一且创建后不可变更（官方「允许更新」为否）。改名意味着新建项目，不能指望模板更新。
- schema `AllowedPattern`：

```text
^[a-zA-Z][-a-zA-Z0-9_]{0,62}[a-zA-Z0-9]$
```

- 即总长 2–64 个字符：首字符必须是英文字母，末字符是英文字母或数字，中间允许字母、数字、连字符 `-`、下划线 `_`。
- 由此排除的常见写法：单字符名称、数字开头、以 `-` 或 `_` 结尾、包含中文、点号、空格等其他字符。
- 同一模板按环境声明多个项目时，每个会创建的声明都要各自满足上述正则；条件能否同时成立、可否复用同名的判据见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)「同名多声明的取舍」。

## 最小声明与参数绑定

`Name` 可用满足上述正则的字符串字面量，或引用承接外部输入的 String 参数（局部片段；资源键与参数名均为占位符，仅示意结构，资源键的确定规则见下文）：

```json
"<项目逻辑ID>": {
  "Type": "ALIYUN::ServerlessDev::Project",
  "Properties": { "Name": { "Ref": "ProjectName" } }
}
```

- **资源取值约束不等于参数字段。** 资源 `Name` 的 `AllowedPattern` 是资源取值约束，不表示参数必须附加 `MinLength`、`MaxLength` 或 `AllowedPattern`；需要参数侧提前校验时可与资源约束保持一致，但不要把资源 schema 自动展开成额外参数字段。
- **「必填、无默认值」由不写 `Default` 表达，且到此为止。** [官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)明确，创建资源栈时未传入且无 `Default` 的参数会直接报错，必填性由引擎保证。`Required` 是另一个可选属性，官方标注「仅在前端体现效果，并不影响参数的验证」：它不能加强必填校验，省略 `Default` 后再补 `Required: true` 只是无校验效果的冗余字段。表达必填就只省略 `Default`，不依赖、也不叠加 `Required`。
- **显式绑定到本项目。** 无论字面量还是参数，`Name` 都要绑定到本资源的 `Properties.Name`，不要误用其他资源的输入；服务端仍按资源定义校验名称。
- **资源键（逻辑 ID）是模板内的引用锚点。** `Resources` 的键按模板设计确定并保持稳定，资源类型只写入 `Type`，不要把键写成类型短名（如 `Project`）；本文示例中的键名与参数名只是占位符，不构成改名依据。输出 `Fn::GetAtt` 的第一个元素必须是同一个键，且必须是本模板 `Resources` 中已声明的资源逻辑 ID（写法见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)「可用的输出写法」）。确需重命名资源键时，同步改齐全部 `Ref`、`Fn::GetAtt` 等下游引用；回读时把资源键与引用一并核对，避免两者一起偏离原设计。

## 复用已有项目还是同栈新建

- 本资源是创建型资源，现有证据只覆盖新建项目，未说明如何接管已有项目；不要假设声明同名 `Name` 即可「复用」或「接管」已有项目。需要引用已有项目时，先经官方渠道确认支持方式，不要虚构导入或引用写法。
- 唯一性由服务端在创建时校验；离线按正则自查只能保证格式合法，不能证明名称可用。唯一性的作用范围（账号内还是地域内等）现有资料未给出，以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)或 ROS `GetResourceType` 实时返回为准。
- 需要换名时按新建项目规划，并评估既有项目与环境的去留和迁移，而不是修改 `Name` 后更新栈。
- **同一模板内多个声明共用名称**：`Condition` 只决定是否创建，不豁免 `Name` 唯一性。条件可能同时成立的声明必须各取不同合法名称；只有能证明每次至多一个声明生效时才可复用同名。条件重叠的核对顺序与改名/收紧条件的取舍见[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)「同名多声明的取舍」。

## 描述与标签在创建时定稿

- `Description`（string，可选）与 `Labels`（map，可选）在[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)中均标注「允许更新：否」：创建后不能指望通过栈更新补改描述或标签，需要时在创建前一并确定。
- `Labels` 是 map 配置对象，不是列表。`Labels` 的键值约束未在现有摘录中给出，使用前经 ROS `GetResourceType` 或官方资源页核对，不要按其他产品的标签规则推断。

## 易错边界

- 把 `Name` 当作可更新字段设计：命名返工只能新建项目；想靠栈更新补改 `Description`、`Labels` 同样行不通。
- 以为挂了不同 `Condition` 就能共用同一 `Name`：条件只控制创建，可能同时成立时仍违反唯一性，见「复用已有项目还是同栈新建」。
- 名称踩正则边界：单字符、数字开头、`-`/`_` 结尾、非 ASCII 字符都不匹配。
- 把 `Labels` 写成列表项，或在未核对官方定义前给它假定键值规则。
- 用 `Required: true` 表达或「叠加加强」必填：必填由不写 `Default` 已完整表达，`Required` 仅影响前端展示、不影响校验，补上它只是冗余字段，见「最小声明与参数绑定」。

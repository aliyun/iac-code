# 创建项目与命名规划

[返回 Serverless 开发平台入口](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)。创建即部署的配置见[创建即部署与部署角色选择](knowledge://clouds/aliyun/products/serverlessdev/auto-deploy.md)。

## 何时采用

只需要项目本身、部署留待后续安排，或规划新项目的名称、描述、标签时阅读本页。只建项目且不带条件时，本页即完整查阅路径：「命名约束」→「最小声明与参数绑定」，输出取该资源 `Fn::GetAtt` 的 `Name`（见[入口「关键约束」](knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md)），不必再读部署或输出专题；涉及条件或多环境输出时才读[输出项目信息与按条件创建](knowledge://clouds/aliyun/products/serverlessdev/outputs-and-conditions.md)。单独声明 `ALIYUN::ServerlessDev::Project` 并省略 `Spec.TemplateConfig` 即可只创建项目；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)未要求该资源依赖其他资源类型。

## 命名约束（设计前定稿）

依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)属性表与 ROS `GetResourceType` 属性摘要：

- `Name`（string）必填，需唯一且创建后不可变更（官方「允许更新」为否）。改名意味着新建项目，不能指望模板更新。
- schema `AllowedPattern`：

```text
^[a-zA-Z][-a-zA-Z0-9_]{0,62}[a-zA-Z0-9]$
```

- 即总长 2–64 个字符：首字符必须是英文字母，末字符是英文字母或数字，中间允许字母、数字、连字符 `-`、下划线 `_`。
- 由此排除的常见写法：单字符名称、数字开头、以 `-` 或 `_` 结尾、包含中文、点号、空格等其他字符。

## 最小声明与参数绑定

`Name` 可用满足上述正则的字符串字面量，或引用调用方提供的 String 参数（局部片段，占位符仅示意结构）：

```json
"Project": {
  "Type": "ALIYUN::ServerlessDev::Project",
  "Properties": { "Name": { "Ref": "ProjectName" } }
}
```

- **参数字段按调用方约定，最小化。** 只保留 `Type` 与调用方点名的字段（如 `NoEcho`、`AllowedValues`、`AssociationProperty`）；`Description`、`Label`、长度或正则校验等未点名内容一律不自行补写，是否保留某字段以调用方约定为准，不凭模板惯例添加。资源 `Name` 的 `AllowedPattern` 是资源取值约束，不表示参数必须附加 `MinLength`、`MaxLength` 或 `AllowedPattern`；需要参数侧提前校验时可以选择与资源约束保持一致，但不要把资源 schema 自动展开成额外参数字段。
- **「必填、无默认值」由不写 `Default` 表达。** [官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)明确，创建资源栈时未传入且无 `Default` 的参数会直接报错，必填性由引擎保证。`Required` 是另一个可选属性，官方标注「仅在前端体现效果，并不影响参数的验证」；调用方要求「必填、无默认值」不等于点名 `Required`，此时参数只写 `Type`（及点名字段）并省略 `Default`，仅当调用方点名 `Required` 时才写它。
- **显式绑定到本项目。** 无论字面量还是参数，都要绑定到本资源的 `Properties.Name`，不要误用其他资源的输入；服务端仍按资源定义校验名称。
- **逻辑 ID 三处一致。** 调用方点名资源或组件名时，`Resources` 的键按其原文确定，不要用资源类型短名替换；参数命名规则中的「逻辑 ID」与输出 `Fn::GetAtt` 的第一个元素都指同一个键，且必须是本模板已声明的资源逻辑 ID。回读时把「资源键 → 由它派生的参数名 → `Fn::GetAtt` 目标」一并核对，避免逻辑 ID 换成类型短名后参数名与输出引用同时偏离调用方约定。

## 复用已有项目还是同栈新建

- 本资源是创建型资源，现有证据只覆盖新建项目，未说明如何接管已有项目；不要假设声明同名 `Name` 即可「复用」或「接管」已有项目。需要引用已有项目时，先经官方渠道确认支持方式，不要虚构导入或引用写法。
- 唯一性由服务端在创建时校验；离线按正则自查只能保证格式合法，不能证明名称可用。唯一性的作用范围（账号内还是地域内等）现有资料未给出，以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)或 ROS `GetResourceType` 实时返回为准。
- 需要换名时按新建项目规划，并评估既有项目与环境的去留和迁移，而不是修改 `Name` 后更新栈。

## 描述与标签在创建时定稿

- `Description`（string，可选）与 `Labels`（map，可选）在[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project)中均标注「允许更新：否」：创建后不能指望通过栈更新补改描述或标签，需要时在创建前一并确定。
- `Labels` 是 map 配置对象，不是列表。`Labels` 的键值约束未在现有摘录中给出，使用前经 ROS `GetResourceType` 或官方资源页核对，不要按其他产品的标签规则推断。

## 易错边界

- 把 `Name` 当作可更新字段设计：命名返工只能新建项目；想靠栈更新补改 `Description`、`Labels` 同样行不通。
- 名称踩正则边界：单字符、数字开头、`-`/`_` 结尾、非 ASCII 字符都不匹配。
- 把 `Labels` 写成列表项，或在未核对官方定义前给它假定键值规则。
- 用 `Required: true` 表达「必填参数」：必填由不写 `Default` 表达，`Required` 仅影响前端展示、不影响校验，见「最小声明与参数绑定」。

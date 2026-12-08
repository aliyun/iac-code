# Serverless 开发平台（ServerlessDev）ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/serverlessdev/serverlessdev.md`。适用范围：在 `ROSTemplateFormatVersion` 为 `2015-09-01` 的原生 ROS 模板中声明 `ALIYUN::ServerlessDev::Project` 创建 Serverless 开发平台项目，涵盖属性填写、依赖与命名约束、条件创建、`Ref` / `Fn::GetAtt` 输出写法与离线校验。字段约束以随任务提供的离线官方 ROS 资源目录与 `GetResourceType` 属性摘要为准（见「来源与未覆盖字段」）；未覆盖字段与版本差异在使用前查询官方 schema 确认。本页仅覆盖模板生成与离线校验，不宣称库存、权限、部署结果或运行时健康已验证。

## 能力导航

- 资源声明、依赖与属性约束：见「ALIYUN::ServerlessDev::Project」。
- 输出与引用写法：见「输出属性（Fn::GetAtt 与 Ref）」「引用与命名规则」。
- 最小模板示例：见「最小模板示例（占位符）」。
- 按参数取值决定是否创建：见「条件创建（可选能力）」。
- 生成约束与易错差异：见「模板生成约束」「常见易错点」。
- 未覆盖字段的查询与重试：见「查询顺序与重试」。
- 交付前检查：见「必要的离线校验」。

## ALIYUN::ServerlessDev::Project

用于创建一个 Serverless 开发平台项目。现有离线证据未表明该资源必须依赖其他资源类型，可在模板中独立声明；不要为其虚构配套资源或部署前置条件。如需与其他云服务配套，先经官方文档或 schema 确认关联方式，不得凭 API/SDK 参数推断 ROS 依赖关系。

### Properties 属性

以下属性均位于 `Resources.<逻辑ID>.Properties` 下（完整属性路径已列出）：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.Name` | string | 是 | 项目名称，需唯一且创建后不可变更。`AllowedPattern`：`^[a-zA-Z][-a-zA-Z0-9_]{0,62}[a-zA-Z0-9]$`，即总长度 2–64 个字符，首字符为英文字母，末字符为英文字母或数字，中间允许字母、数字、连字符 `-`、下划线 `_`。 |
| `Properties.Description` | string | 否 | 项目描述。 |
| `Properties.Labels` | map | 否 | 项目标签，键值对配置对象，不是列表。 |
| `Properties.Spec` | map | 否 | 项目配置对象。 |

`Properties.Spec` 支持以下配置：

| 属性路径 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Properties.Spec.RoleArn` | string | 否 | 部署项目时使用的 RAM 角色 ARN。省略时使用本账号的 `aliyundevsdefaultrole`。自定义角色仅授予模板部署所需权限。 |
| `Properties.Spec.TemplateConfig` | map | 否 | 配置非空时会创建默认环境并自动部署项目。仅创建项目时省略此项。 |
| `Properties.Spec.TemplateConfig.TemplateName` | string | 条件必填 | 提供 `TemplateConfig` 时必须指定的模板名称。 |
| `Properties.Spec.TemplateConfig.Parameters` | map | 否 | 参数键和类型由选定的模板定义。 |

### 输出属性（Fn::GetAtt 与 Ref）

- 已核实的 `Fn::GetAtt` 输出属性仅 `Name`（项目名称），写法：`{"Fn::GetAtt": ["<逻辑ID>", "Name"]}`，其中 `<逻辑ID>` 必须是同一模板 `Resources` 中已声明的该类型资源的逻辑 ID。其他 GetAtt 属性名未经核实，需要时查询官方 schema，不得随意使用。
- `Ref` 对该资源的返回值在现有证据中未确认；使用前查询官方 schema，不得臆断返回内容。

## 引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位符仅用于说明结构，不构成命名建议，实际模板以用户指定命名为准。
- `Ref` 的合法目标分三类：模板中已声明的资源、`Parameters` 中已声明的参数、支持的 ROS 伪参数（具体清单以 ROS 官方文档为准，本页未核实）。
- `Fn::GetAtt` 只能获取模板中已声明资源的合法输出属性：第一个元素必须是已声明资源的逻辑 ID，不能把参数或伪参数作为被取属性的资源；第二个元素必须是该资源类型支持的输出属性。
- 两个运算符的合法目标集合不同，须分别表述，不得合并或混用。
- 引用前确认目标资源已在同一模板 `Resources` 中声明；带 `Condition` 的资源未创建时，取该资源属性的输出应挂同一条件（见「条件创建（可选能力）」）。

## 最小模板示例（占位符）

以下示例仅创建项目。`ProjectName` 由调用方提供。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "ProjectName": {
      "Type": "String",
      "MinLength": 2,
      "MaxLength": 64,
      "AllowedPattern": "^[a-zA-Z][-a-zA-Z0-9_]{0,62}[a-zA-Z0-9]$"
    }
  },
  "Resources": {
    "Project": {
      "Type": "ALIYUN::ServerlessDev::Project",
      "Properties": {
        "Name": {
          "Ref": "ProjectName"
        }
      }
    }
  },
  "Outputs": {
    "Name": {
      "Label": "项目名称",
      "Value": {
        "Fn::GetAtt": [
          "Project",
          "Name"
        ]
      }
    }
  }
}
```

`Name` 也可直接取满足 `AllowedPattern` 的字符串字面量；使用 `Ref` 时目标必须符合「引用与命名规则」。

## 条件创建（可选能力）

需要按参数取值决定是否创建项目时，可用 `Conditions` 配合 `Fn::Equals`，并在资源与引用它的输出上挂同一 `Condition`：

例如，`Conditions.CreateProject` 可定义为 `{"Fn::Equals": [{"Ref": "Environment"}, "production"]}`。先在 `Parameters` 中声明 String 参数 `Environment`。

- 资源侧写 `"Condition": "<条件名>"`；条件不成立时资源不创建，取该资源属性的输出也必须挂同一条件，否则输出会引用不存在的资源。
- 用户明确要求的全部条件都必须声明并保留，不得因暂无资源或输出引用而删除。
- 条件名、参数 `AllowedValues` 的取值与顺序按用户指定填写；是否启用条件创建由用户要求决定，不属于该资源的必填约束。

## 模板生成约束

- 生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选属性或其默认值。`Description`、`Labels`、`Spec` 均为可选能力：`Description` 用于补充描述，`Labels` 用于打标签，`Spec` 可配置部署角色和可触发自动部署的项目模板。仅创建项目时省略 `TemplateConfig`。
- 用户以文字指定的资源模式、版本、规格或配套云服务选择，要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 参数与输出的元数据（如 `Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata`）只按用户指定的字段和值填写，不主动添加未要求的元数据；`AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内。
- 顶层键 `ROSTemplateFormatVersion` 区分大小写，须逐字写为 `ROSTemplateFormatVersion`，取值 `2015-09-01`，不得改动字母大小写。
- 每个资源显式给出 `Properties` 对象；本资源至少包含必填的 `Name`。
- 本页的资源类型约束仅适用于 `ALIYUN::ServerlessDev::Project`，不据此删除或修改模板中其他非目标资源；用户指定的命名、取值、顺序与未授权改动的部分必须逐字保留。任务要求仅使用指定资源与输出时，不额外添加资源或输出。
- 任务必需但未确认的字段（如 `Ref` 返回值），应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；仍无法确认时在交付说明中明示缺口，不得猜测或虚构默认值、产品范围。

## 查询顺序与重试

1. 先读本页与随附离线官方知识。本页已覆盖所需字段时，直接据此离线构建模板，无需调用在线元数据或文档检索工具。
2. 仅当字段未被本页覆盖、或需确认版本差异时，再查询 ROS `GetResourceType`（`ResourceType=ALIYUN::ServerlessDev::Project`）或「来源与未覆盖字段」中的官方文档页。
3. 在线工具报临时性失败（如元数据暂不可用、DNS 解析失败）时：短暂等待后对同一调用重试一次；仍失败则回退到本页已核实知识继续构建，如实报告临时故障并在交付说明中明确「未能在线确认 schema」。不得把临时失败当作该 API 或资源不支持，也不得凭猜测补写未核实字段。

## 常见易错点

- `Name` 需唯一且创建后不可变更：创建前规划好命名，不要期望通过模板更新改名，避免复用已有项目名。唯一性由服务端在创建时校验，离线校验无法证明名称可用或部署会成功。
- `Name` 格式边界：最短 2 个字符（单字符不匹配），不能以数字开头，不能以 `-` 或 `_` 结尾，不能包含字母、数字、`-`、`_` 以外的字符（如中文、点号、空格）；生成前按 `AllowedPattern` 自查。
- `Labels` 与 `Spec` 是 `Properties` 下的 map 配置对象，不是列表项。
- 不要把 `Fn::GetAtt` 用于参数或伪参数，不要引用未声明的资源，`TemplateConfig.Parameters` 随选定模板变化，填写前核对该模板定义。

## 必要的离线校验

1. 模板写入文件后回读并解析 JSON，确认语法有效；`ROSTemplateFormatVersion` 逐字为 `"2015-09-01"`（区分大小写）。
2. 资源 `Type` 拼写与 `ALIYUN::ServerlessDev::Project` 完全一致；每个资源显式写出 `Properties`。
3. 必填属性 `Name` 存在：给字面量时按 `AllowedPattern` 校验；给引用时确认 `Ref` 目标已声明，并核对参数定义与取值约束。
4. 所有 `Ref` / `Fn::GetAtt` 目标均已声明且符合「引用与命名规则」；`Fn::GetAtt` 第一个元素为已声明资源逻辑 ID，第二个元素为该资源的合法输出属性（本资源已核实为 `Name`）。
5. 条件资源与条件输出一一对应（挂同一 `Condition`）；用户要求的全部条件均已声明并保留。
6. 用户指定的逻辑 ID、参数名、输出名、取值顺序与引用表达式逐项一致；用户要求保留的内容未被改动，未添加要求之外的资源、输出或元数据。

以上仅覆盖模板生成与离线校验，不代表库存、权限、部署结果或运行时健康已验证。

## 来源与未覆盖字段

- 官方资源文档（属性类型、必填性、`AllowedPattern`、输出属性 `Name` 的依据）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-serverlessdev-project
- 本页字段摘要来自随任务提供的离线官方知识（官方 ROS 资源目录与 `GetResourceType` 属性摘要），资源类型名与离线官方资源目录中的类型名逐字核对一致。
- 未覆盖字段：`Labels` 键值约束、`Ref` 对该资源的返回值、名称唯一性的作用范围、ROS 伪参数具体清单及版本差异；使用时以 ROS `GetResourceType`（`ALIYUN::ServerlessDev::Project`）实时返回或上述官方文档页为准，确认后再写入模板。

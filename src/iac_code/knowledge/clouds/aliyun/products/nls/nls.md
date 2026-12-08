# 智能语音交互 NLS：ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/nls/nls.md`。适用于编写或修改涉及阿里云智能语音交互（NLS）的 ROS 原生模板，当前覆盖资源类型 `ALIYUN::NLS::Project`。字段约束依据官方 GetResourceType 属性摘要（离线提供）整理；本页仅支撑模板生成与离线 JSON 校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

- [查询顺序与离线环境指引](#查询顺序与离线环境指引)
- [资源关系与覆盖范围](#资源关系与覆盖范围)
- [输入约束](#输入约束)
- [可引用输出](#可引用输出)
- [最小使用场景](#最小使用场景)
- [条件化创建通用模式](#条件化创建通用模式)
- [引用与命名通用规则](#引用与命名通用规则)
- [易错差异与必要校验](#易错差异与必要校验)
- [官方来源](#官方来源)

相关通用规范页：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（AssociationProperty、Label、参数分组）。

## 查询顺序与离线环境指引

1. 先查本页的字段约束、输出属性与引用规则。
2. 涉及本页未覆盖的字段、版本差异或联动约束（如 `Name`/`Description` 的长度与字符限制、`ProjectType` 与 `SdkType` 的条件必填关系、`Ref` 返回值、其他 NLS 资源类型）时，查询目标官方 schema（ROS `GetResourceType`、官方资源目录或官方文档页）；不得凭字段名、API/SDK 参数或类比推断 ROS 层级与约束。
3. 无法确认的必需字段，在交付说明中明确标注未确认，不得猜测填写。
4. `GetResourceType` 元数据临时不可用时：短暂等待后重试同一调用一次；仍失败则如实报告临时故障，改用本页与离线官方资料，不得据此判定该 API 或资源类型不受支持或不存在。
5. 文档搜索或网页抓取出现 DNS 解析失败（如 `Temporary failure in name resolution`）等网络错误时：属离线环境限制，不要反复重试网络请求，改用本页与离线官方知识继续工作；来源仍记录官方 URL，未确认项明确标注。

## 资源关系与覆盖范围

- `ALIYUN::NLS::Project` 表示一个智能语音交互项目，可独立声明：官方类型摘要中没有必填的前置资源或配套资源，也无嵌套配置对象或列表项；不要虚构依赖或配套资源。
- 官方摘要未列出其他 NLS 资源类型；任务涉及其他类型时，先查询官方资源目录或 `GetResourceType`，不要凭类比推断字段。
- `Name` 为必填字符串，可用字面量或通过 `Ref` 引用已声明的字符串参数；项目创建后可通过 `Fn::GetAtt` 获取 `AppKey`、`ProjectId`，供模板内其他已声明资源或 Outputs 引用。
- 本页覆盖范围为上述资源的 4 个输入属性与 2 个输出属性；其他字段、嵌套结构或版本差异未在本页确认。

## 输入约束

以下属性均直接位于 `ALIYUN::NLS::Project` 的 `Properties` 下，为一级扁平字符串字段，不是 Parameters 字段，也不属于嵌套配置对象或列表项：

| 属性路径 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `Properties.Name` | string | 必填 | 项目名称；摘要未给出长度与字符约束 |
| `Properties.Description` | string | 可选 | 项目描述 |
| `Properties.ProjectType` | string | 可选 | 项目类型，AllowedValues：`SpeechRecognitionAndSynthesisAndAnalysis`、`SpeechRecognitionOnly`、`SpeechSynthesisOnly`、`DeviceSDKSolution` |
| `Properties.SdkType` | string | 可选 | SDK 类型，AllowedValues：`DeviceSideSolutionSDK`、`StandardTTSOfflineSDK`、`ProTTSOfflineSDK` |

- 枚举取值必须逐字匹配对应 AllowedValues，区分大小写，不得翻译、改写或自造变体；不得混淆 `ProjectType` 与 `SdkType` 两组枚举值。
- 用户明确指定的类型、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也须显式写入。
- 摘要未给出 `ProjectType` 与 `SdkType` 的联动或条件必填关系，也未给出 `Name`、`Description` 的长度与字符限制；不得据此推断条件必填，需要确认时查询目标官方 schema，无法确认则在交付说明中注明。

## 可引用输出

`ALIYUN::NLS::Project` 经 `Fn::GetAtt` 可获取的输出属性：

| 属性 | 说明 |
| --- | --- |
| `AppKey` | 项目标识。语音服务鉴权使用单独的访问令牌，示例仅输出 `ProjectId`。 |
| `ProjectId` | 项目 ID |

- 局部示例：`{"Fn::GetAtt": ["<项目资源逻辑ID>", "ProjectId"]}`。属性名必须逐字使用上表标识，不在表内的属性名不得臆造；其他属性未在离线定义中列出，使用前应查询官方 schema。
- `Ref` 对该资源的返回值未在摘要中给出；任务依赖时查询官方文档确认，不得猜测。

## 最小使用场景

创建 NLS 项目并输出 `ProjectId`。调用方提供项目名称。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "ProjectName": {
      "Type": "String",
      "Label": {
        "en": "Project",
        "zh-cn": "项目"
      }
    }
  },
  "Resources": {
    "SpeechProject": {
      "Type": "ALIYUN::NLS::Project",
      "Properties": {
        "Name": {
          "Ref": "ProjectName"
        }
      }
    }
  },
  "Outputs": {
    "ProjectId": {
      "Label": {
        "en": "Project ID",
        "zh-cn": "项目 ID"
      },
      "Value": {
        "Fn::GetAtt": [
          "SpeechProject",
          "ProjectId"
        ]
      }
    }
  }
}
```

仅写入必填的 `Name`；`Description`、`ProjectType`、`SdkType` 等可选属性只在用户明确要求或满足启用条件时按上表约束写入。

`Label` 按共享规范执行：所有输出必须定义 `Label`（见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）；每个参数添加中英文显示名 `Label`（`en`/`zh-cn`，见 [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。`Label` 是控制台显示元数据，不属于“不主动补齐可选默认值”所指的业务可选属性；`AssociationProperty`、`AssociationPropertyMetadata` 仍仅在用户明确指定时填写。

## 条件化创建通用模式

按环境或开关选择性创建资源是通用 ROS 机制，不是 NLS 产品的全局限制。通用做法：

1. 声明 String 参数，用 `AllowedValues` 依序列出全部合法取值。
2. 为每个取值声明一个条件，使用 `Fn::Equals`：第一个操作数 `Ref` 该参数，第二个操作数为对应取值。
3. 在资源与相关输出上通过 `Condition` 挂接对应条件；引用条件化资源的输出应挂接相同条件，避免引用未创建的资源。

```json
{
  "Conditions": {
    "IsProduction": {
      "Fn::Equals": [
        {
          "Ref": "Environment"
        },
        "prod"
      ]
    }
  }
}
```

声明 `Environment` 为 String 参数，再在受该条件控制的资源及其输出上设置 `"Condition": "IsProduction"`。参数名、条件名与取值均由用户指定，逐字保留。条件只控制是否创建，不改变属性约束。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、条件名、输出名同样逐字保留。
- `Ref` 的合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数（具体集合以官方文档为准）。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法输出属性；不能把参数或伪参数作为被取属性的资源。
- 两个运算符的合法目标集合不同，复核时须分别逐项核对，不得合并为同一组合法目标。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（包括参数 `Default`）；可选能力可以介绍并说明启用条件，但只在用户要求或场景明确需要时按约束启用。
- 用户未授权改动的既有内容必须保留；资源类型约束仅适用于本次涉及的目标资源，不得据此删除或改写既有非目标资源。
- 参数元数据 `AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户明确指定的字段和值填写，不主动添加未指定的元数据。
- 任务必需但本页未确认的字段，应查询目标官方 schema；无法确认时明确说明，不得臆造。

## 易错差异与必要校验

易错点：

- 把参数或伪参数作为 `Fn::GetAtt` 的目标，或把 `Ref` 与 `Fn::GetAtt` 的合法目标混为一组。
- 混淆 `ProjectType` 与 `SdkType` 两组枚举值，或改写枚举原文。
- 主动补齐用户未要求的可选属性或参数 `Default`。
- 输出遗漏 `Label`，或参数缺少中英文 `Label`（共享规范要求，见最小使用场景）。
- 引用条件化资源的输出未挂接相同条件。
- 在线元数据临时不可用即断言 API 或资源类型不受支持（见查询指引）。

必要校验（离线）：

1. 模板可解析为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. `Type` 拼写为 `ALIYUN::NLS::Project`；每个资源显式给出 `Properties`；必填 `Properties.Name` 已提供，且为字符串或合法引用表达式。
3. `ProjectType`、`SdkType` 如出现，取值在对应 AllowedValues 内；属性名与输出属性名逐字匹配官方定义。
4. `Ref` 目标为已声明资源、参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源，属性属于 `AppKey`、`ProjectId`；两类目标分别核对。
5. 按用户指定的引用写法逐项核对表达式；即使知识库示例使用另一种有效写法，也按当前用户约束输出；用户指定的 ID 与命名未被改动。
6. 使用条件时：条件已挂接在对应资源与输出上，且条件化资源与其输出的条件一致。
7. 写入后回读，确认用户指定的资源、参数、输出与元数据无遗漏、无改名。
8. 共享规范：所有输出已定义 `Label`；每个参数含中英文 `Label`（`en`/`zh-cn`）。

本页知识仅覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- [ALIYUN::NLS::Project](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nls-project)
- [智能语音交互接入与鉴权](https://help.aliyun.com/zh/isi/getting-started/start-here/)
- 未覆盖字段与版本差异以 ROS `GetResourceType` 返回的官方 schema 为准。

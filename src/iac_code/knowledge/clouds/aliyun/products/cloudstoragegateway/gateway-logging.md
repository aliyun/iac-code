# 为既有网关启用日志

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页覆盖创建资源 `ALIYUN::CloudStorageGateway::GatewayLogging`：为既有网关启用日志投递，日志目标由日志服务（SLS）的 project 与 logstore 名称指定。本资源不创建网关，目标网关是环境前置条件。字段依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gatewaylogging)。

## 必填输入与依赖

以下均为 `Properties` 下顶层 string 属性，三项缺一不可：

- `GatewayId`：要启用日志的既有网关 ID，由调用方提供；同一模板已声明 `ALIYUN::CloudStorageGateway::Gateway` 时，可经 `{"Fn::GetAtt": ["<网关逻辑ID>", "GatewayId"]}` 引用其输出，形成先建网关、后启用日志的隐式依赖。它是**输入**属性；Gateway 的 `GatewayId` 是**输出**属性，名称相同但层级与方向不同，可经 `Fn::GetAtt` 对接，不得同名互换。取单个网关 ID（string），不能整体接收列表类输出。
- `SlsProject`：SLS 的 project 名称（名称而非 ID），由调用方提供。
- `SlsLogstore`：SLS 的 logstore（日志库）名称（名称而非 ID），由调用方提供。与 `SlsProject` 是两个独立属性，分别指定项目与项目内的日志库，不得合并、互换或省略其一。

官方属性表未列出可选属性；其他部署模式的条件必选项与名称长度/字符集约束未确认，需要时查官方 schema（`GetResourceType`），不得从 Gateway、StorageBundle 或 SLS 侧 API/SDK 参数推断额外必填项或嵌套结构。

## 返回值与引用

官方文档「返回值 Fn::GetAtt」为**无**：不得对该资源写入任何 `Fn::GetAtt` 属性，也不得套用 Gateway 的 `GatewayId` 或 StorageBundle 的输出清单。需要引用该资源本身时用 `{"Ref": "<日志资源逻辑ID>"}`（`Ref` 指向已声明资源属 ROS 通用能力，与 `Fn::GetAtt` 的合法目标集合不同）；`Ref` 的实际返回值以部署结果为准，离线不作断言。

## 环境前置条件

目标网关与 SLS project/logstore 须已存在且名称合规；本页不覆盖 SLS 侧项目/日志库的创建资源，需要新建时查询日志服务官方资源目录。服务开通、地域与账号权限、日志是否实际投递均属部署期条件，只能在部署时确认，离线校验不覆盖、不宣称已验证。

## 最短片段

占位符 `Resources` 节选（仅必填属性，逻辑 ID 与参数名替换为用户指定名称并逐字保留，不证明可部署）：

```json
{
  "<日志资源逻辑ID>": {
    "Type": "ALIYUN::CloudStorageGateway::GatewayLogging",
    "Properties": {
      "GatewayId": {"Ref": "<网关ID参数>"},
      "SlsProject": {"Ref": "<项目名参数>"},
      "SlsLogstore": {"Ref": "<日志库名参数>"}
    }
  }
}
```

被 `Ref` 引用的参数须在 `Parameters` 中声明；新建网关的集群/网络条件见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。

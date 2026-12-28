# SSL 证书（CAS）

按证书来源选择 ROS 资源。三种资源可独立使用，输入和输出各自核对。

## 核心选型

| 需求 | ROS 资源 | 输入与输出 |
| --- | --- | --- |
| [创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md) | `ALIYUN::CAS::SslCertificate` | 申请信息包括域名、规格、联系人、验证方式和可选 CSR。用 `Fn::GetAtt` 分别取 `CertificateId` 和 `OrderId` |
| [向 CA 下单](knowledge://clouds/aliyun/products/cas/certificate-order.md) | `ALIYUN::CAS::Order` | 必填 `CertBrand`、`CertType`。按需指定域名数、购买时长和服务。无 `Fn::GetAtt` 输出 |
| [上传已有证书](knowledge://clouds/aliyun/products/cas/certificate-upload.md) | `ALIYUN::CAS::Certificate` | 必填 PEM 格式的 `Cert`、`Key` 和账号内唯一的 `Name`。用 `{"Fn::GetAtt": ["<证书逻辑ID>", "CertId"]}` 取证书 ID |

已有证书也可通过 CLI 的 `UploadUserCertificate` 上传。见[私钥文件传参和命令排障](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。

## 证书部署

- [ROS Order](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order) 的 `Service` 指订单服务。`NoNeed` 不启用，`ExpeditedProduct` 请求协助。普通部署 `DeployProduct` 和国密部署 `SM2DeployProduct` 均不能直接推断证书自动化版本或服务器部署权益。
- 按 HTTPS 终止位置选部署方式。[标准版](https://help.aliyun.com/zh/ssl-certificate/product-overview/billing-overview) 支持对接的云产品，不含 ECS 服务器部署节点。在 ECS 终止 HTTPS 时需自行安装并更新证书。
- 专业版、旗舰版支持[服务器部署](https://help.aliyun.com/zh/ssl-certificate/server-deployment-deploy-the-ssl-certificate-to-cloud-or-on-premises-servers)，需节点授权、部署任务、证书与域名关联及服务器接入（EAB）。仅购买订单不会自动部署。

## 关键边界

- 各资源的属性平铺在 `Properties` 下。保留用户指定的逻辑 ID、参数名和引用，按资源定义填写必填项及所需可选项。仅需控制顺序时用 `DependsOn`。
- 证书、私钥和敏感 JSON 值用参数传入并设 `NoEcho: true`。必填参数省略 `Default`，`Required` 只影响前端展示。见[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 条件创建时，用 String 参数的 `AllowedValues` 列出环境值，例如 `"Conditions": {"IsProd": {"Fn::Equals": [{"Ref": "Environment"}, "prod"]}}`。资源与引用其输出的 Outputs 使用同一 `Condition`。
- Outputs 必填 `Value`，按需填写 `Label`、`Description` 和 `Condition`。按[ROS 模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)核对参数、条件和引用。未确认的属性先查目标资源的 `GetResourceType` 或官方文档。

import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import javax.imageio.ImageIO;

class IconThumbnail {
    public static void main(String[] args) throws Exception {
        BufferedImage src = ImageIO.read(System.in);
        for (int edge : new int[]{128, 96, 72, 56, 44, 36}) {
            double scale = Math.min(1.0, (double) edge / Math.max(src.getWidth(), src.getHeight()));
            int w = Math.max(1, (int) Math.round(src.getWidth() * scale));
            int h = Math.max(1, (int) Math.round(src.getHeight() * scale));
            BufferedImage out = new BufferedImage(w, h, BufferedImage.TYPE_INT_ARGB);
            Graphics2D g = out.createGraphics();
            g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BICUBIC);
            g.drawImage(src, 0, 0, w, h, null);
            g.dispose();
            ByteArrayOutputStream png = new ByteArrayOutputStream();
            ImageIO.write(out, "png", png);
            if (png.size() <= 9198) {
                System.out.write(png.toByteArray());
                System.out.flush();
                return;
            }
        }
        throw new IllegalArgumentException("Icon too large");
    }
}
